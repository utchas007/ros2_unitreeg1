from launch import LaunchDescription
from launch_ros.actions import Node
from ament_index_python.packages import get_package_share_directory


def generate_launch_description():
    share_dir = get_package_share_directory('warehouse_humanoid')
    g1_params = share_dir + '/config/g1_params.yaml'

    return LaunchDescription([
        Node(package='warehouse_humanoid', executable='zone_manager', output='screen'),
        Node(package='warehouse_humanoid', executable='navigator', output='screen'),
        Node(package='warehouse_humanoid', executable='perception_simulator', output='screen'),
        Node(package='warehouse_humanoid', executable='decision_engine', output='screen'),
        Node(package='warehouse_humanoid', executable='visiq_reporter', output='screen'),
        Node(package='warehouse_humanoid', executable='warehouse_visualizer', output='screen'),
        Node(
            package='warehouse_humanoid',
            executable='g1_command_bridge',
            name='unitree_g1',
            output='screen',
            parameters=[g1_params],
        ),
    ])
