import json

import rclpy
from rclpy.node import Node
from std_msgs.msg import String


class VisiQReporter(Node):
    def __init__(self):
        super().__init__('visiq_reporter')
        self.subscription = self.create_subscription(
            String,
            '/visiq/updates',
            self.handle_update,
            10,
        )
        self.get_logger().info('VisiQ reporter started.')

    def handle_update(self, msg):
        update = json.loads(msg.data)
        pretty = json.dumps(update, indent=2)
        self.get_logger().info(f'VisiQ update:\n{pretty}')


def main(args=None):
    rclpy.init(args=args)
    node = VisiQReporter()
    rclpy.spin(node)
    node.destroy_node()
    rclpy.shutdown()
