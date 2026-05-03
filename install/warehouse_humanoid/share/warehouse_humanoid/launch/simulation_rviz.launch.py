from launch import LaunchDescription
from launch_ros.actions import Node
from ament_index_python.packages import get_package_share_directory


def generate_launch_description():
    share_dir = get_package_share_directory('warehouse_humanoid')
    g1_params = share_dir + '/config/g1_params.yaml'
    rviz_cfg = share_dir + '/rviz/warehouse_sim.rviz'
    urdf_path = share_dir + '/urdf/g1_29dof_with_hand_rev_1_0.urdf'

    with open(urdf_path, 'r', encoding='utf-8') as urdf_file:
        robot_description = urdf_file.read()

    return LaunchDescription([
        Node(package='warehouse_humanoid', executable='zone_manager', output='screen'),
        Node(package='warehouse_humanoid', executable='navigator', output='screen'),
        Node(package='warehouse_humanoid', executable='perception_simulator', output='screen'),
        Node(package='warehouse_humanoid', executable='decision_engine', output='screen'),
        Node(package='warehouse_humanoid', executable='visiq_reporter', output='screen'),
        Node(package='warehouse_humanoid', executable='warehouse_visualizer', output='screen'),
        Node(package='warehouse_humanoid', executable='obstacle_interactive_editor', output='screen'),
        Node(package='warehouse_humanoid', executable='robot_pose_publisher', output='screen'),
        Node(
            package='warehouse_humanoid',
            executable='joint_state_zero_publisher',
            output='screen',
            parameters=[{'urdf_path': urdf_path, 'rate_hz': 20.0}],
        ),
        Node(
            package='robot_state_publisher',
            executable='robot_state_publisher',
            output='screen',
            parameters=[{'robot_description': robot_description}],
        ),
        Node(
            package='warehouse_humanoid',
            executable='g1_command_bridge',
            name='unitree_g1',
            output='screen',
            parameters=[g1_params],
        ),
        Node(
            package='rviz2',
            executable='rviz2',
            name='rviz2',
            output='screen',
            arguments=['-d', rviz_cfg],
        ),
    ])

