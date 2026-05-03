import json
import math
from datetime import datetime, timezone

import rclpy
from rclpy.node import Node
from std_msgs.msg import String


class PerceptionSimulator(Node):
    def __init__(self):
        super().__init__('perception_simulator')
        self.robot_id = self.declare_parameter('robot_id', 'unitree_g1_01').value
        self.obstruction_distance_m = float(
            self.declare_parameter('obstruction_distance_m', 0.8).value
        )

        self.publisher = self.create_publisher(String, '/warehouse/events', 10)
        self.subscription = self.create_subscription(
            String,
            '/warehouse/current_zone',
            self.handle_current_zone,
            10,
        )
        self.zone_sub = self.create_subscription(
            String,
            '/warehouse/zones',
            self.handle_zone_config,
            10,
        )

        self.zone_events = {
            'Dock': ('Dock Congestion', 'High'),
            'Staging': ('Pallet Present', 'Medium'),
            'Picking': ('Zone Clear', 'Low'),
        }
        self.primary_route = ['Dock', 'Staging', 'Picking']
        self.reroute_route = ['Staging', 'Dock']
        self.zones = {}
        self.obstacles = []

        self.get_logger().info('Perception simulator started.')

    def handle_zone_config(self, msg):
        payload = json.loads(msg.data)
        self.zones = payload.get('zones', {})
        self.obstacles = payload.get('obstacles', [])

    def handle_current_zone(self, msg):
        zone_update = json.loads(msg.data)
        zone = zone_update.get('zone', 'Unknown')
        route_name = zone_update.get('route_name', 'primary')
        route_index = int(zone_update.get('route_index', 0))
        route_sequence = zone_update.get('route_sequence')

        event_name, severity = self.zone_events.get(zone, ('Zone Clear', 'Low'))
        obstacle = next((o for o in self.obstacles if o.get('zone') == zone), None)

        # Geometry-triggered obstruction: an obstacle close to the active segment
        # should raise Path Obstructed and activate reroute logic.
        obstruction = self._find_obstruction(route_name, route_index, route_sequence)
        if obstruction is not None:
            event_name = 'Path Obstructed'
            severity = 'High'
            obstacle = obstruction

        event_payload = {
            'robot_id': self.robot_id,
            'zone': zone,
            'event': event_name,
            'severity': severity,
            'timestamp': datetime.now(timezone.utc).isoformat(),
        }

        if obstacle and event_name in ('Dock Congestion', 'Path Obstructed'):
            event_payload['obstacle_id'] = obstacle.get('id')
            event_payload['obstacle_type'] = obstacle.get('type')
            event_payload['obstacle_position'] = {
                'x': obstacle.get('x', 0.0),
                'y': obstacle.get('y', 0.0),
            }
            if obstruction is not None:
                event_payload['blocked_segment'] = [
                    self._active_segment_start(route_name, route_index, route_sequence),
                    self._active_segment_end(route_name, route_index, route_sequence),
                ]

        ros_msg = String()
        ros_msg.data = json.dumps(event_payload)
        self.publisher.publish(ros_msg)
        self.get_logger().info(f'Published event: {ros_msg.data}')

    def _resolve_route(self, route_name, route_sequence):
        if isinstance(route_sequence, list) and len(route_sequence) >= 2:
            return route_sequence
        return self.reroute_route if route_name == 'reroute' else self.primary_route

    def _find_obstruction(self, route_name, route_index, route_sequence=None):
        route = self._resolve_route(route_name, route_sequence)
        if route_index < 0 or route_index >= len(route) - 1:
            return None

        start_zone = route[route_index]
        end_zone = route[route_index + 1]

        if start_zone not in self.zones or end_zone not in self.zones:
            return None

        ax = float(self.zones[start_zone].get('x', 0.0))
        ay = float(self.zones[start_zone].get('y', 0.0))
        bx = float(self.zones[end_zone].get('x', 0.0))
        by = float(self.zones[end_zone].get('y', 0.0))

        for obstacle in self.obstacles:
            px = float(obstacle.get('x', 0.0))
            py = float(obstacle.get('y', 0.0))
            if self._distance_point_to_segment(px, py, ax, ay, bx, by) <= self.obstruction_distance_m:
                return obstacle
        return None

    def _active_segment_start(self, route_name, route_index, route_sequence=None):
        route = self._resolve_route(route_name, route_sequence)
        if 0 <= route_index < len(route):
            return route[route_index]
        return None

    def _active_segment_end(self, route_name, route_index, route_sequence=None):
        route = self._resolve_route(route_name, route_sequence)
        if 0 <= route_index + 1 < len(route):
            return route[route_index + 1]
        return None

    @staticmethod
    def _distance_point_to_segment(px, py, ax, ay, bx, by):
        abx = bx - ax
        aby = by - ay
        ab_len_sq = abx * abx + aby * aby
        if ab_len_sq <= 1e-9:
            return math.hypot(px - ax, py - ay)

        apx = px - ax
        apy = py - ay
        t = max(0.0, min(1.0, (apx * abx + apy * aby) / ab_len_sq))
        cx = ax + t * abx
        cy = ay + t * aby
        return math.hypot(px - cx, py - cy)


def main(args=None):
    rclpy.init(args=args)
    node = PerceptionSimulator()
    rclpy.spin(node)
    node.destroy_node()
    rclpy.shutdown()
