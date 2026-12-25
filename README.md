# ROS2 - Haritada Beş Noktaya Gezinme

## 1. Projenin Amacı

Bu projede ROS2 ve Nav2 kullanılarak TurtleBot3 robotunun haritadaki beş ayrı noktaya sırayla gitmesi sağlanmıştır. Harita SLAM ile çıkarılmış, noktalar parametre dosyasından okunmuştur. Bonus kapsamında her noktaya varış sonucu ekrana yazdırılmıştır.

## 2. Kullanılan Teknolojiler

- Ubuntu 22.04
- ROS2 Humble
- Python
- Gazebo
- RViz2
- TurtleBot3 (burger)
- Cartographer (SLAM)
- Nav2
- rclpy
- nav2_simple_commander
- YAML

## 3. ROS2 Paketinin Oluşturulması

```bash
cd ~/turtlebot3_ws/src
ros2 pkg create tb3_gezgin_py --build-type ament_python --license Apache-2.0 --dependencies rclpy nav2_simple_commander geometry_msgs visualization_msgs
```

![Klasör yapısı](ekran_goruntuleri/01_klasor_yapisi.png)

**Şekil 1.** ROS2 paketinin dosya ve klasör yapısı. Düğüm kodu, parametre dosyası, launch dosyası ve harita aynı paket içerisinde bulunmaktadır.

## 4. Haritanın Çıkarılması (SLAM)

`turtlebot3_world` dünyası Gazebo'da başlatılmış ve robot ortamda gezdirilerek Cartographer ile harita oluşturulmuştur. Aşağıdaki komutların her biri ayrı bir terminalde çalıştırılmaktadır.

```bash
export TURTLEBOT3_MODEL=burger
ros2 launch turtlebot3_gazebo turtlebot3_world.launch.py
```

```bash
export TURTLEBOT3_MODEL=burger
ros2 launch turtlebot3_cartographer cartographer.launch.py use_sim_time:=true
```

Robotu klavye ile gezdirmek için aşağıdaki komut kullanılabilmektedir.

```bash
export TURTLEBOT3_MODEL=burger
ros2 run turtlebot3_teleop teleop_keyboard
```

Harita tamamlandığında `~/map` olarak kaydedilmiş ve paketin `maps` klasörüne kopyalanmıştır.

```bash
ros2 run nav2_map_server map_saver_cli -f ~/map
cp ~/map.pgm ~/map.yaml ~/turtlebot3_ws/src/tb3_gezgin_py/maps/
```

![SLAM haritası](ekran_goruntuleri/02_harita.png)

**Şekil 2.** SLAM ile çıkarılan `turtlebot3_world` haritası. Siyah bölgeler duvarları ve sütunları, beyaz bölgeler robotun gidebileceği alanı, gri bölgeler ise bilinmeyen alanı göstermektedir.

Harita kaydedildikten sonra tüm terminaller kapatılmış ve kaydedilen harita dosyaları ile devam edilmiştir.

## 5. Projenin Çalışma Mantığı

`gezgin.py` dosyasında `gezgin` düğümü oluşturulmuştur. Düğüm aşağıdaki adımları izlemektedir:

- Beş nokta `config/noktalar.yaml` dosyasından okunmaktadır.
- `setInitialPose()` ile robotun başlangıç konumu Nav2'ye bildirilmektedir.
- `waitUntilNav2Active()` ile Nav2'nin hazır olması beklenmektedir.
- `goToPose()` ile robot sıradaki noktaya gönderilmektedir.
- `isTaskComplete()` ile hareketin bitip bitmediği kontrol edilmekte, `getResult()` ile sonuç alınmaktadır.

Bir noktaya belirlenen sürede ulaşılamazsa hedef iptal edilmekte ve sıradaki noktaya geçilmektedir.

## 6. Noktaların Parametre Dosyasından Okunması

Noktalar `[x, y, yaw]` biçiminde tanımlanmıştır. Konumlar metre, yön açısı radyan cinsindendir.

| Nokta | x | y | yaw |
| --- | --- | --- | --- |
| nokta_1 | 1.45 | -1.20 | 0.0 |
| nokta_2 | 2.55 | -0.05 | 1.57 |
| nokta_3 | 3.80 | 1.00 | 1.57 |
| nokta_4 | 2.55 | 2.20 | 3.14 |
| nokta_5 | 1.45 | 1.05 | 3.14 |

Haritanın (0, 0) noktası, robotun haritalamaya başladığı konumdur. Noktalar değiştirildiğinde paketin yeniden derlenmesi gerekmektedir.

## 7. Paketin Derlenmesi

```bash
cd ~/turtlebot3_ws
source /opt/ros/humble/setup.bash
colcon build --packages-select tb3_gezgin_py
source install/setup.bash
```

![Derleme](ekran_goruntuleri/03_derleme.png)

**Şekil 3.** ROS2 paketinin `colcon build` komutu ile başarıyla derlenmesi.

## 8. Projenin Çalıştırılması

Birinci terminalde simülasyon başlatılmaktadır.

```bash
export TURTLEBOT3_MODEL=burger
ros2 launch turtlebot3_gazebo turtlebot3_world.launch.py
```

İkinci terminalde Nav2, RViz2 ve gezgin düğümü tek bir launch dosyası ile başlatılmaktadır.

```bash
source ~/turtlebot3_ws/install/setup.bash
export TURTLEBOT3_MODEL=burger
ros2 launch tb3_gezgin_py gezgin.launch.py
```

![Birinci noktaya gidiş](ekran_goruntuleri/04_birinci_nokta.png)

**Şekil 4.** Robotun kaydedilen harita üzerinde birinci noktaya gitmesi. Numaralı yeşil daireler parametre dosyasından okunan beş noktayı göstermektedir.

![Beşinci noktaya gidiş](ekran_goruntuleri/05_besinci_nokta.png)

**Şekil 5.** Robotun dördüncü noktadan beşinci noktaya gitmesi. Turuncu çizgi Nav2 tarafından planlanan yolu, kırmızı noktalar lazer taramasını göstermektedir.

![Görevin tamamlanması](ekran_goruntuleri/06_gorev_tamamlandi.png)

**Şekil 6.** Robotun beşinci noktaya ulaşması. Navigation 2 panelindeki "reached" ifadesi son hedefe varıldığını göstermektedir.

## 9. Varış Sonuçlarının Yazdırılması (Bonus)

Her noktaya varış sonucu ve geçen süre terminale yazdırılmıştır. Sonuçlar `VARDI`, `BAŞARISIZ` veya `İPTAL EDİLDİ` olarak gösterilmekte, görev sonunda özet verilmektedir.

Nav2 açıkken düğüm tek başına da çalıştırılabilmektedir:

```bash
cd ~/turtlebot3_ws
ros2 run tb3_gezgin_py gezgin --ros-args --params-file src/tb3_gezgin_py/config/noktalar.yaml
```

![Terminal çıktısı](ekran_goruntuleri/07_terminal_ciktisi.png)

**Şekil 7.** `gezgin` düğümünün günlük kaydındaki varış sonuçlarının terminalde gösterilmesi. Robotun beş noktanın tamamına ulaştığı görülmektedir.

## 10. Sonuç

Bu projede SLAM ile çıkarılan harita kullanılarak TurtleBot3 robotunun beş noktaya sırayla gitmesi sağlanmıştır. Noktalar YAML parametre dosyasından okunmuş ve her noktanın varış sonucu ekrana yazdırılmıştır. Yapılan testte robot beş noktanın tamamına başarıyla ulaşmıştır.
