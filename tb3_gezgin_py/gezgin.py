"""TurtleBot3'ü haritadaki noktalara sırayla götüren düğüm."""

import math

from geometry_msgs.msg import PoseStamped
from nav2_simple_commander.robot_navigator import BasicNavigator, TaskResult
import rclpy
from rclpy.duration import Duration
from rclpy.node import Node
from visualization_msgs.msg import Marker, MarkerArray

SONUC_METNI = {
    TaskResult.SUCCEEDED: 'VARDI',
    TaskResult.CANCELED: 'İPTAL EDİLDİ (zaman aşımı)',
    TaskResult.FAILED: 'BAŞARISIZ',
}


def poz_olustur(x, y, yaw):
    """Verilen x, y (metre) ve yaw (radyan) için map çerçevesinde poz döndür."""
    poz = PoseStamped()
    # Zaman damgası boş (0) bırakılır: Nav2 en güncel dönüşümü kullanır.
    poz.header.frame_id = 'map'
    poz.pose.position.x = x
    poz.pose.position.y = y
    # Düzlemde dönüş yalnızca z ekseni etrafındadır; yaw -> kuaterniyon.
    poz.pose.orientation.z = math.sin(yaw / 2.0)
    poz.pose.orientation.w = math.cos(yaw / 2.0)
    return poz


class GezginParametreleri(Node):
    """Noktaları parametre dosyasından okur ve RViz2'de işaretler."""

    def __init__(self):
        super().__init__('gezgin')
        # Tipi verilip değeri verilmeyen parametreler dosyadan gelmek zorundadır.
        self.declare_parameter('baslangic', [0.0, 0.0, 0.0])
        self.declare_parameter('zaman_asimi', 180.0)
        self.declare_parameter('noktalar', rclpy.Parameter.Type.STRING_ARRAY)

        self.baslangic = self.uclu_oku('baslangic')
        self.zaman_asimi = self.get_parameter('zaman_asimi').value

        self.noktalar = []
        for isim in self.get_parameter('noktalar').value:
            self.declare_parameter(isim, rclpy.Parameter.Type.DOUBLE_ARRAY)
            self.noktalar.append((isim, self.uclu_oku(isim)))

        # Nav2'nin RViz2 ayarı /waypoints konusundaki işaretleri gösterir.
        self.isaret_yayini = self.create_publisher(MarkerArray, 'waypoints', 10)

    def uclu_oku(self, isim):
        """[x, y, yaw] biçimindeki parametreyi oku ve uzunluğunu denetle."""
        deger = list(self.get_parameter(isim).value)
        if len(deger) != 3:
            raise ValueError(f'{isim} parametresi [x, y, yaw] olmalı: {deger}')
        return deger

    def noktalari_isaretle(self):
        """Her noktaya RViz2'de bir daire ve sıra numarası çiz."""
        dizi = MarkerArray()
        for sira, (_, (x, y, _)) in enumerate(self.noktalar, start=1):
            for tur in (Marker.CYLINDER, Marker.TEXT_VIEW_FACING):
                isaret = Marker()
                isaret.header.frame_id = 'map'
                isaret.ns = 'daire' if tur == Marker.CYLINDER else 'numara'
                isaret.id = sira
                isaret.type = tur
                isaret.pose.position.x = x
                isaret.pose.position.y = y
                isaret.pose.orientation.w = 1.0
                isaret.color.a = 1.0
                if tur == Marker.CYLINDER:
                    isaret.scale.x = isaret.scale.y = 0.25
                    isaret.scale.z = 0.02
                    isaret.color.g = 0.6
                else:
                    isaret.pose.position.y = y + 0.28
                    isaret.pose.position.z = 0.3
                    isaret.scale.z = 0.3
                    isaret.color.r = 0.8
                    isaret.text = str(sira)
                dizi.markers.append(isaret)
        self.isaret_yayini.publish(dizi)


def noktaya_git(navigator, dugum, hedef):
    """Tek bir noktaya git; (sonuç, geçen saniye) döndür."""
    rclpy.spin_once(dugum, timeout_sec=0.1)
    basla = dugum.get_clock().now()
    if not navigator.goToPose(poz_olustur(*hedef)):
        return TaskResult.FAILED, 0.0

    sinir = Duration(seconds=dugum.zaman_asimi)
    iptal_istendi = False
    while not navigator.isTaskComplete():
        # /clock mesajları işlensin ki süre simülasyon zamanıyla ölçülsün.
        rclpy.spin_once(dugum, timeout_sec=0.0)
        if not iptal_istendi and dugum.get_clock().now() - basla > sinir:
            navigator.cancelTask()
            iptal_istendi = True

    gecen = (dugum.get_clock().now() - basla).nanoseconds / 1e9
    return navigator.getResult(), gecen


def main(args=None):
    """Noktaları sırayla gez ve her varış sonucunu ekrana yazdır."""
    rclpy.init(args=args)
    dugum = GezginParametreleri()
    navigator = BasicNavigator()
    log = dugum.get_logger()

    try:
        navigator.setInitialPose(poz_olustur(*dugum.baslangic))
        navigator.waitUntilNav2Active()
        # İlk /clock mesajı gelmeden saat 0'dır; süre ölçümü için bekle.
        while dugum.get_clock().now().nanoseconds == 0:
            rclpy.spin_once(dugum, timeout_sec=0.1)

        sonuclar = []
        toplam = len(dugum.noktalar)
        for sira, (isim, hedef) in enumerate(dugum.noktalar, start=1):
            dugum.noktalari_isaretle()
            log.info(f'[{sira}/{toplam}] {isim} hedefine gidiliyor: '
                     f'x={hedef[0]:.2f}, y={hedef[1]:.2f}')
            sonuc, sure = noktaya_git(navigator, dugum, hedef)
            metin = SONUC_METNI.get(sonuc, 'BİLİNMİYOR')
            log.info(f'[{sira}/{toplam}] {isim}: {metin} ({sure:.1f} s)')
            sonuclar.append((isim, sonuc, metin))

        log.info('----- ÖZET -----')
        for isim, _, metin in sonuclar:
            log.info(f'{isim}: {metin}')
        varilan = sum(s == TaskResult.SUCCEEDED for _, s, _ in sonuclar)
        log.info(f'Varılan nokta: {varilan}/{toplam}')
    except KeyboardInterrupt:
        pass
    finally:
        navigator.destroy_node()
        dugum.destroy_node()
        rclpy.try_shutdown()


if __name__ == '__main__':
    main()
