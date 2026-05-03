from setuptools import find_packages, setup
from glob import glob

package_name = 'warehouse_humanoid'

setup(
    name=package_name,
    version='0.1.0',
    packages=find_packages(exclude=['test']),
    data_files=[
        ('share/ament_index/resource_index/packages', ['resource/' + package_name]),
        ('share/' + package_name, ['package.xml']),
        ('share/' + package_name + '/config', glob('config/*.yaml')),
        ('share/' + package_name + '/launch', glob('launch/*.py')),
        ('share/' + package_name + '/rviz', glob('rviz/*.rviz')),
        ('share/' + package_name + '/urdf', glob('urdf/*.urdf')),
        ('share/' + package_name + '/urdf/g1_meshes', glob('urdf/g1_meshes/*')),
    ],
    install_requires=['setuptools', 'PyYAML'],
    zip_safe=True,
    maintainer='prototype',
    maintainer_email='prototype@example.com',
    description='Warehouse humanoid ROS2 simulation prototype with modular nodes.',
    license='Apache-2.0',
    tests_require=['pytest'],
    entry_points={
        'console_scripts': [
            'zone_manager = warehouse_humanoid.zone_manager:main',
            'navigator = warehouse_humanoid.navigator:main',
            'perception_simulator = warehouse_humanoid.perception_simulator:main',
            'decision_engine = warehouse_humanoid.decision_engine:main',
            'visiq_reporter = warehouse_humanoid.visiq_reporter:main',
            'g1_command_bridge = warehouse_humanoid.g1_command_bridge:main',
            'warehouse_visualizer = warehouse_humanoid.warehouse_visualizer:main',
            'obstacle_interactive_editor = warehouse_humanoid.obstacle_interactive_editor:main',
            'robot_pose_publisher = warehouse_humanoid.robot_pose_publisher:main',
            'joint_state_zero_publisher = warehouse_humanoid.joint_state_zero_publisher:main',
        ],
    },
)

