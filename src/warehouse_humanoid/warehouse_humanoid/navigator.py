import json
from datetime import datetime, timezone

import rclpy
from rclpy.node import Node
from std_msgs.msg import String


class Navigator(Node):
    def __init__(self):
        super().__init__('navigator')
        self.robot_id = self.declare_parameter('robot_id', 'unitree_g1_01').value

        # Round trip on the same corridor: forward then back.
        self.primary_route = ['Dock', 'Staging', 'Picking', 'Staging', 'Dock']
        self.reroute_route = ['Staging', 'Dock']
        self.route = list(self.primary_route)
        self.route_name = 'primary'
        self.index = 0
        self.reroute_active = False

        self.publisher = self.create_publisher(String, '/warehouse/current_zone', 10)
        self.decision_sub = self.create_subscription(
            String,
            '/visiq/updates',
            self.handle_decision_update,
            10,
        )
        self.timer = self.create_timer(4.0, self.publish_next_zone)
        self.get_logger().info('Navigator started.')

    def handle_decision_update(self, msg):
        update = json.loads(msg.data)
        event = update.get('event')
        status = update.get('status')

        # Convert obstruction events into a real navigation reroute sequence.
        if event == 'Path Obstructed' and status == 'Stopped' and not self.reroute_active:
            blocked_segment = update.get('blocked_segment') or []
            reroute_route, reroute_name = self._choose_reroute(blocked_segment)
            self.reroute_active = True
            self.route = reroute_route
            self.route_name = reroute_name
            self.index = 0
            self.get_logger().warning(f'Reroute activated: {" -> ".join(self.route)}')

    def _choose_reroute(self, blocked_segment):
        if len(blocked_segment) == 2:
            start_zone, end_zone = blocked_segment
            # Forward bypass when Dock->Staging is obstructed.
            if start_zone == 'Dock' and end_zone == 'Staging':
                return ['Dock', 'Picking'], 'reroute_bypass_staging'
            # Fallback return when Staging->Picking is obstructed.
            if start_zone == 'Staging' and end_zone == 'Picking':
                return ['Staging', 'Dock'], 'reroute_return_dock'
        return list(self.reroute_route), 'reroute'

    def publish_next_zone(self):
        if self.index >= len(self.route):
            if self.reroute_active:
                self.reroute_active = False
                self.route = list(self.primary_route)
                self.route_name = 'primary'
            self.index = 0

        zone = self.route[self.index]
        payload = {
            'robot_id': self.robot_id,
            'zone': zone,
            'route_index': self.index,
            'route_name': self.route_name,
            'route_sequence': self.route,
            'reroute_active': self.reroute_active,
            'timestamp': datetime.now(timezone.utc).isoformat(),
        }

        msg = String()
        msg.data = json.dumps(payload)
        self.publisher.publish(msg)
        self.get_logger().info(f"Navigating to zone: {zone} ({payload['route_name']})")

        self.index += 1


def main(args=None):
    rclpy.init(args=args)
    node = Navigator()
    rclpy.spin(node)
    node.destroy_node()
    rclpy.shutdown()
