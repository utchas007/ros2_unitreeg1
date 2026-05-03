import json

import rclpy
from rclpy.node import Node
from std_msgs.msg import String
from visualization_msgs.msg import Marker, MarkerArray
from geometry_msgs.msg import Point


class WarehouseVisualizer(Node):
    def __init__(self):
        super().__init__('warehouse_visualizer')
        self.current_zone = None
        self.reroute_active = False
        self.route_sequence = ['Dock', 'Staging', 'Picking']
        self.zones = {}
        self.obstacles = []
        self.cleared_stale_markers = False

        self.marker_pub = self.create_publisher(MarkerArray, '/warehouse/markers', 10)
        self.create_subscription(String, '/warehouse/zones', self.handle_zones, 10)
        self.create_subscription(String, '/warehouse/current_zone', self.handle_current_zone, 10)
        self.timer = self.create_timer(1.0, self.publish_markers)

        self.get_logger().info('Warehouse visualizer started.')

    def handle_zones(self, msg):
        payload = json.loads(msg.data)
        self.zones = payload.get('zones', {})
        self.obstacles = payload.get('obstacles', [])

    def handle_current_zone(self, msg):
        payload = json.loads(msg.data)
        self.current_zone = payload.get('zone')
        self.reroute_active = bool(payload.get('reroute_active', False))
        sequence = payload.get('route_sequence')
        if isinstance(sequence, list) and sequence:
            self.route_sequence = sequence

    def publish_markers(self):
        if not self.zones:
            return

        markers = MarkerArray()
        if not self.cleared_stale_markers:
            clear_marker = Marker()
            clear_marker.action = Marker.DELETEALL
            markers.markers.append(clear_marker)
            self.cleared_stale_markers = True

        marker_id = 0

        for zone_name, coords in self.zones.items():
            x = float(coords.get('x', 0.0))
            y = float(coords.get('y', 0.0))

            zone_marker = Marker()
            zone_marker.header.frame_id = 'map'
            zone_marker.header.stamp = self.get_clock().now().to_msg()
            zone_marker.ns = 'zones'
            zone_marker.id = marker_id
            zone_marker.type = Marker.CUBE
            zone_marker.action = Marker.ADD
            zone_marker.pose.position.x = x
            zone_marker.pose.position.y = y
            zone_marker.pose.position.z = 0.1
            zone_marker.pose.orientation.w = 1.0
            zone_marker.scale.x = 0.9
            zone_marker.scale.y = 0.9
            zone_marker.scale.z = 0.2
            zone_marker.color.r = 0.2
            zone_marker.color.g = 0.6
            zone_marker.color.b = 0.9
            zone_marker.color.a = 0.8
            markers.markers.append(zone_marker)
            marker_id += 1

            label_marker = Marker()
            label_marker.header.frame_id = 'map'
            label_marker.header.stamp = self.get_clock().now().to_msg()
            label_marker.ns = 'zone_labels'
            label_marker.id = marker_id
            label_marker.type = Marker.TEXT_VIEW_FACING
            label_marker.action = Marker.ADD
            label_marker.pose.position.x = x
            label_marker.pose.position.y = y
            label_marker.pose.position.z = 0.8
            label_marker.pose.orientation.w = 1.0
            label_marker.scale.z = 0.35
            label_marker.color.r = 1.0
            label_marker.color.g = 1.0
            label_marker.color.b = 1.0
            label_marker.color.a = 1.0
            label_marker.text = zone_name
            markers.markers.append(label_marker)
            marker_id += 1

        for obstacle in self.obstacles:
            ox = float(obstacle.get('x', 0.0))
            oy = float(obstacle.get('y', 0.0))
            obstacle_marker = Marker()
            obstacle_marker.header.frame_id = 'map'
            obstacle_marker.header.stamp = self.get_clock().now().to_msg()
            obstacle_marker.ns = 'obstacles'
            obstacle_marker.id = marker_id
            obstacle_marker.type = Marker.CYLINDER
            obstacle_marker.action = Marker.ADD
            obstacle_marker.pose.position.x = ox
            obstacle_marker.pose.position.y = oy
            obstacle_marker.pose.position.z = 0.35
            obstacle_marker.pose.orientation.w = 1.0
            obstacle_marker.scale.x = 0.45
            obstacle_marker.scale.y = 0.45
            obstacle_marker.scale.z = 0.7
            obstacle_marker.color.r = 0.9
            obstacle_marker.color.g = 0.1
            obstacle_marker.color.b = 0.1
            obstacle_marker.color.a = 1.0
            markers.markers.append(obstacle_marker)
            marker_id += 1

            obs_label = Marker()
            obs_label.header.frame_id = 'map'
            obs_label.header.stamp = self.get_clock().now().to_msg()
            obs_label.ns = 'obstacle_labels'
            obs_label.id = marker_id
            obs_label.type = Marker.TEXT_VIEW_FACING
            obs_label.action = Marker.ADD
            obs_label.pose.position.x = ox
            obs_label.pose.position.y = oy
            obs_label.pose.position.z = 0.9
            obs_label.pose.orientation.w = 1.0
            obs_label.scale.z = 0.25
            obs_label.color.r = 1.0
            obs_label.color.g = 0.9
            obs_label.color.b = 0.9
            obs_label.color.a = 1.0
            obs_label.text = obstacle.get('type', 'Obstacle')
            markers.markers.append(obs_label)
            marker_id += 1

        route_marker = Marker()
        route_marker.header.frame_id = 'map'
        route_marker.header.stamp = self.get_clock().now().to_msg()
        route_marker.ns = 'route'
        route_marker.id = marker_id
        route_marker.type = Marker.LINE_STRIP
        route_marker.action = Marker.ADD
        route_marker.pose.orientation.w = 1.0
        route_marker.scale.x = 0.08
        route_marker.color.r = 1.0
        route_marker.color.g = 0.8
        route_marker.color.b = 0.1
        route_marker.color.a = 1.0

        for zone_name in self.route_sequence:
            if zone_name in self.zones:
                p = Point()
                p.x = float(self.zones[zone_name].get('x', 0.0))
                p.y = float(self.zones[zone_name].get('y', 0.0))
                p.z = 0.35
                route_marker.points.append(p)
        markers.markers.append(route_marker)
        marker_id += 1

        self.marker_pub.publish(markers)


def main(args=None):
    rclpy.init(args=args)
    node = WarehouseVisualizer()
    rclpy.spin(node)
    node.destroy_node()
    rclpy.shutdown()
