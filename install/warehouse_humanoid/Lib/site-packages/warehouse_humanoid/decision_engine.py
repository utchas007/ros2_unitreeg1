import json
from datetime import datetime, timezone

import rclpy
from rclpy.node import Node
from std_msgs.msg import String


class DecisionEngine(Node):
    def __init__(self):
        super().__init__('decision_engine')

        self.robot_id = self.declare_parameter('robot_id', 'unitree_g1_01').value

        self.subscription = self.create_subscription(
            String,
            '/warehouse/events',
            self.handle_event,
            10,
        )

        self.publisher = self.create_publisher(String, '/visiq/updates', 10)

        self.rules = {
            'Dock Congestion': {
                'status': 'Blocked',
                'action': 'Flag delay event',
            },
            'Path Obstructed': {
                'status': 'Stopped',
                'action': 'Stop and request reroute',
            },
            'Pallet Present': {
                'status': 'Detected',
                'action': 'Log pallet presence',
            },
            'Zone Clear': {
                'status': 'Complete',
                'action': 'Mark zone task complete',
            },
        }

        self.get_logger().info('Decision engine started.')

    def handle_event(self, msg):
        event_data = json.loads(msg.data)

        zone = event_data.get('zone', 'Unknown')
        event = event_data.get('event', 'Unknown')

        decision = self.make_decision(event)

        output = {
            'robot_id': event_data.get('robot_id', self.robot_id),
            'zone': zone,
            'status': decision['status'],
            'event': event,
            'action': decision['action'],
            'severity': event_data.get('severity', 'Unknown'),
            'timestamp': datetime.now(timezone.utc).isoformat(),
        }
        if 'obstacle_id' in event_data:
            output['obstacle_id'] = event_data.get('obstacle_id')
        if 'obstacle_type' in event_data:
            output['obstacle_type'] = event_data.get('obstacle_type')
        if 'obstacle_position' in event_data:
            output['obstacle_position'] = event_data.get('obstacle_position')
        if 'blocked_segment' in event_data:
            output['blocked_segment'] = event_data.get('blocked_segment')

        ros_msg = String()
        ros_msg.data = json.dumps(output)

        self.publisher.publish(ros_msg)
        self.get_logger().info(f'Published update: {ros_msg.data}')

    def make_decision(self, event):
        return self.rules.get(
            event,
            {
                'status': 'Unknown',
                'action': 'Send for manual review',
            },
        )


def main(args=None):
    rclpy.init(args=args)
    node = DecisionEngine()
    rclpy.spin(node)
    node.destroy_node()
    rclpy.shutdown()
