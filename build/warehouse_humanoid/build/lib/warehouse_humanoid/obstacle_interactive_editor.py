import json

import rclpy
from rclpy.node import Node
from std_msgs.msg import String
from visualization_msgs.msg import InteractiveMarker
from visualization_msgs.msg import InteractiveMarkerControl
from visualization_msgs.msg import Marker
from interactive_markers import InteractiveMarkerServer


class ObstacleInteractiveEditor(Node):
    def __init__(self):
        super().__init__('obstacle_interactive_editor')
        self.server = InteractiveMarkerServer(self, 'warehouse_obstacles')
        self.override_pub = self.create_publisher(String, '/warehouse/obstacles_override', 10)
        self.zones_sub = self.create_subscription(String, '/warehouse/zones', self.handle_zones, 10)

        self.obstacles = []
        self.zones = {}
        self.initialized = False
        self.get_logger().info('Obstacle interactive editor started.')

    def handle_zones(self, msg):
        payload = json.loads(msg.data)
        self.zones = payload.get('zones', {})
        incoming = payload.get('obstacles', [])

        # Initialize from zone manager once; after that, preserve interactive edits.
        if not self.initialized:
            self.obstacles = [dict(o) for o in incoming]
            self._rebuild_interactive_markers()
            self.initialized = True
            self._publish_override()

    def _rebuild_interactive_markers(self):
        self.server.clear()

        for obstacle in self.obstacles:
            marker = InteractiveMarker()
            marker.header.frame_id = 'map'
            marker.name = obstacle.get('id', f'obs_{len(self.obstacles)}')
            marker.description = obstacle.get('type', 'Obstacle')
            marker.pose.position.x = float(obstacle.get('x', 0.0))
            marker.pose.position.y = float(obstacle.get('y', 0.0))
            marker.pose.position.z = 0.35
            marker.pose.orientation.w = 1.0
            marker.scale = 0.8

            visual_control = InteractiveMarkerControl()
            visual_control.always_visible = True
            # Make the visible cylinder itself draggable in RViz.
            visual_control.interaction_mode = InteractiveMarkerControl.MOVE_PLANE

            cyl = Marker()
            cyl.type = Marker.CYLINDER
            cyl.scale.x = 0.45
            cyl.scale.y = 0.45
            cyl.scale.z = 0.7
            cyl.color.r = 0.9
            cyl.color.g = 0.1
            cyl.color.b = 0.1
            cyl.color.a = 0.9
            visual_control.markers.append(cyl)
            marker.controls.append(visual_control)

            move_3d = InteractiveMarkerControl()
            move_3d.name = 'move_3d'
            move_3d.interaction_mode = InteractiveMarkerControl.MOVE_3D
            marker.controls.append(move_3d)

            self.server.insert(marker, feedback_callback=self._feedback_cb)

        self.server.applyChanges()

    def _feedback_cb(self, feedback):
        updated = False
        for obstacle in self.obstacles:
            if obstacle.get('id') == feedback.marker_name:
                obstacle['x'] = float(feedback.pose.position.x)
                obstacle['y'] = float(feedback.pose.position.y)
                obstacle['zone'] = self._closest_zone(obstacle['x'], obstacle['y'])
                updated = True
                break

        if updated:
            self._publish_override()

    def _closest_zone(self, x, y):
        best_zone = None
        best_dist = float('inf')
        for zone_name, coords in self.zones.items():
            zx = float(coords.get('x', 0.0))
            zy = float(coords.get('y', 0.0))
            d2 = (x - zx) ** 2 + (y - zy) ** 2
            if d2 < best_dist:
                best_dist = d2
                best_zone = zone_name
        return best_zone

    def _publish_override(self):
        msg = String()
        msg.data = json.dumps({'obstacles': self.obstacles})
        self.override_pub.publish(msg)


def main(args=None):
    rclpy.init(args=args)
    node = ObstacleInteractiveEditor()
    rclpy.spin(node)
    node.destroy_node()
    rclpy.shutdown()
