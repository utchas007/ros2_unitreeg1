import json
from datetime import datetime, timezone

import rclpy
from rclpy.node import Node
from std_msgs.msg import Bool, String


class G1CommandBridge(Node):
    def __init__(self):
        super().__init__('g1_command_bridge')
        self.robot_id = self.declare_parameter('robot_id', 'unitree_g1_01').value
        self.command_topic = self.declare_parameter('command_topic', '/unitree_g1/command_intent').value
        self.estop_topic = self.declare_parameter('estop_topic', '/unitree_g1/estop').value

        self.subscription = self.create_subscription(
            String,
            '/visiq/updates',
            self.handle_update,
            10,
        )

        self.command_pub = self.create_publisher(String, self.command_topic, 10)
        self.estop_pub = self.create_publisher(Bool, self.estop_topic, 10)
        self.get_logger().info('G1 command bridge started.')

    def handle_update(self, msg):
        update = json.loads(msg.data)
        status = update.get('status', 'Unknown')
        zone = update.get('zone', 'Unknown')
        event = update.get('event', 'Unknown')

        command = self._map_to_command(status=status, zone=zone, event=event)
        command_payload = {
            'robot_id': self.robot_id,
            'mode': command['mode'],
            'target_zone': zone,
            'reason': event,
            'action': command['action'],
            'timestamp': datetime.now(timezone.utc).isoformat(),
        }

        cmd_msg = String()
        cmd_msg.data = json.dumps(command_payload)
        self.command_pub.publish(cmd_msg)

        stop_msg = Bool()
        stop_msg.data = command['estop']
        self.estop_pub.publish(stop_msg)

        self.get_logger().info(f'G1 command intent: {cmd_msg.data} | estop={stop_msg.data}')

    def _map_to_command(self, status: str, zone: str, event: str):
        if status in ('Blocked', 'Stopped'):
            return {
                'mode': 'HOLD',
                'action': 'Wait for operator or reroute task',
                'estop': True,
            }

        if status in ('Complete', 'Detected'):
            return {
                'mode': 'WALK',
                'action': f'Proceed to next waypoint after {zone}',
                'estop': False,
            }

        return {
            'mode': 'SAFE_IDLE',
            'action': f'Manual review required for event: {event}',
            'estop': True,
        }


def main(args=None):
    rclpy.init(args=args)
    node = G1CommandBridge()
    rclpy.spin(node)
    node.destroy_node()
    rclpy.shutdown()
