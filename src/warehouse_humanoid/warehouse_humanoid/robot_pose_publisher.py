import json
import math

import rclpy
from rclpy.node import Node
from std_msgs.msg import String
from geometry_msgs.msg import TransformStamped
from tf2_ros import TransformBroadcaster


class RobotPosePublisher(Node):
    def __init__(self):
        super().__init__('robot_pose_publisher')
        self.tf_broadcaster = TransformBroadcaster(self)
        self.base_height = float(self.declare_parameter('base_height', 0.78).value)
        self.walk_speed_mps = float(self.declare_parameter('walk_speed_mps', 1.0).value)

        self.current_x = 0.0
        self.current_y = 0.0
        self.target_x = 0.0
        self.target_y = 0.0
        self.yaw = 0.0
        self.zone_coords = {
            'Dock': (0.0, 0.0),
            'Staging': (4.0, 2.0),
            'Picking': (8.0, 1.0),
        }

        self.create_subscription(
            String,
            '/warehouse/current_zone',
            self.handle_zone_update,
            10,
        )
        self.create_subscription(
            String,
            '/warehouse/zones',
            self.handle_zone_map,
            10,
        )

        # Publish continuously so RViz always has a valid map->pelvis transform.
        self.dt = 0.1
        self.timer = self.create_timer(self.dt, self.publish_transform)
        self.get_logger().info('Robot pose publisher started.')

    def handle_zone_map(self, msg):
        payload = json.loads(msg.data)
        zones = payload.get('zones', {})
        parsed = {}
        for name, coords in zones.items():
            parsed[name] = (float(coords.get('x', 0.0)), float(coords.get('y', 0.0)))
        if parsed:
            self.zone_coords = parsed

    def handle_zone_update(self, msg):
        update = json.loads(msg.data)
        zone = update.get('zone')
        self.target_x, self.target_y = self.zone_coords.get(zone, (0.0, 0.0))

    def publish_transform(self):
        dx = self.target_x - self.current_x
        dy = self.target_y - self.current_y
        dist = math.hypot(dx, dy)

        if dist > 1e-6:
            step = min(self.walk_speed_mps * self.dt, dist)
            self.current_x += step * (dx / dist)
            self.current_y += step * (dy / dist)
            self.yaw = math.atan2(dy, dx)

        transform = TransformStamped()
        transform.header.stamp = self.get_clock().now().to_msg()
        transform.header.frame_id = 'map'
        transform.child_frame_id = 'pelvis'

        transform.transform.translation.x = self.current_x
        transform.transform.translation.y = self.current_y
        # G1 root frame is pelvis; lift pelvis so feet are near ground plane (z=0).
        transform.transform.translation.z = self.base_height

        transform.transform.rotation.x = 0.0
        transform.transform.rotation.y = 0.0
        transform.transform.rotation.z = math.sin(self.yaw * 0.5)
        transform.transform.rotation.w = math.cos(self.yaw * 0.5)

        self.tf_broadcaster.sendTransform(transform)


def main(args=None):
    rclpy.init(args=args)
    node = RobotPosePublisher()
    rclpy.spin(node)
    node.destroy_node()
    rclpy.shutdown()
