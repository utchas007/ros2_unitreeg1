import json
from pathlib import Path

from ament_index_python.packages import get_package_share_directory
import rclpy
from rclpy.node import Node
from std_msgs.msg import String
import yaml


class ZoneManager(Node):
    def __init__(self):
        super().__init__('zone_manager')
        self.declare_parameter('zones_file', '')

        zones_path_param = self.get_parameter('zones_file').get_parameter_value().string_value
        config = self._load_config(zones_path_param)
        self.zones = config['zones']
        self.obstacles = config['obstacles']

        self.publisher = self.create_publisher(String, '/warehouse/zones', 10)
        self.obstacle_override_sub = self.create_subscription(
            String,
            '/warehouse/obstacles_override',
            self.handle_obstacle_override,
            10,
        )
        self.timer = self.create_timer(1.0, self.publish_zones)
        # Publish immediately so downstream nodes can do obstruction checks
        # before the first navigation ticks.
        self.publish_zones()
        self.get_logger().info('Zone manager started.')

    def _load_config(self, zones_file: str):
        if zones_file:
            path = Path(zones_file)
        else:
            share_dir = Path(get_package_share_directory('warehouse_humanoid'))
            path = share_dir / 'config' / 'zones.yaml'

        if not path.exists():
            self.get_logger().warning(f'Zones file not found at {path}, using defaults.')
            return {
                'zones': {
                    'Dock': {'x': 0.0, 'y': 0.0},
                    'Staging': {'x': 4.0, 'y': 2.0},
                    'Picking': {'x': 8.0, 'y': 1.0},
                },
                'obstacles': [
                    {
                        'id': 'obs_pick_aisle_block',
                        'zone': 'Picking',
                        'x': 7.7,
                        'y': 1.3,
                        'type': 'Aisle Block',
                        'severity': 'High',
                    }
                ],
            }

        with path.open('r', encoding='utf-8') as stream:
            data = yaml.safe_load(stream) or {}

        return {
            'zones': data.get('zones', {}),
            'obstacles': data.get('obstacles', []),
        }

    def publish_zones(self):
        payload = {
            'zones': self.zones,
            'obstacles': self.obstacles,
        }
        msg = String()
        msg.data = json.dumps(payload)
        self.publisher.publish(msg)

    def handle_obstacle_override(self, msg):
        payload = json.loads(msg.data)
        overrides = payload.get('obstacles')
        if isinstance(overrides, list):
            self.obstacles = overrides


def main(args=None):
    rclpy.init(args=args)
    node = ZoneManager()
    rclpy.spin(node)
    node.destroy_node()
    rclpy.shutdown()
