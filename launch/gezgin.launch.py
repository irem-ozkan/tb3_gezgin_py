"""Nav2 ve RViz2'yi bu paketin haritasıyla açar, ardından gezgini başlatır."""

import os

from ament_index_python.packages import get_package_share_directory
from launch import LaunchDescription
from launch.actions import IncludeLaunchDescription
from launch.launch_description_sources import PythonLaunchDescriptionSource
from launch_ros.actions import Node


def nav2_parametre_dosyasi():
    """Seçili TurtleBot3 modelinin hazır Nav2 ayar dosyasını bul."""
    dosya = os.environ.get('TURTLEBOT3_MODEL', 'burger') + '.yaml'
    param = os.path.join(
        get_package_share_directory('turtlebot3_navigation2'), 'param')
    # Bazı sürümlerde Humble ayarları ayrı bir alt klasördedir.
    humble = os.path.join(param, 'humble', dosya)
    return humble if os.path.exists(humble) else os.path.join(param, dosya)


def generate_launch_description():
    """Nav2, RViz2 ve gezgin düğümünü birlikte başlat."""
    paket = get_package_share_directory('tb3_gezgin_py')
    nav2_bringup = get_package_share_directory('nav2_bringup')

    nav2 = IncludeLaunchDescription(
        PythonLaunchDescriptionSource(
            os.path.join(nav2_bringup, 'launch', 'bringup_launch.py')),
        launch_arguments={
            'use_sim_time': 'true',
            'map': os.path.join(paket, 'maps', 'map.yaml'),
            'params_file': nav2_parametre_dosyasi(),
        }.items(),
    )

    rviz = Node(
        package='rviz2',
        executable='rviz2',
        arguments=['-d', os.path.join(paket, 'rviz', 'gezgin.rviz')],
        parameters=[{'use_sim_time': True}],
    )

    # name verilmez: verilirse aynı süreçteki BasicNavigator'ın adı da değişir.
    gezgin = Node(
        package='tb3_gezgin_py',
        executable='gezgin',
        output='screen',
        parameters=[os.path.join(paket, 'config', 'noktalar.yaml')],
    )

    return LaunchDescription([nav2, rviz, gezgin])
