import math
import xml.etree.ElementTree as ET

import rclpy
from rclpy.node import Node
from sensor_msgs.msg import JointState


class JointStateZeroPublisher(Node):
    def __init__(self):
        super().__init__('joint_state_zero_publisher')
        self.declare_parameter('urdf_path', '')
        self.declare_parameter('rate_hz', 20.0)
        self.declare_parameter('walk_frequency_hz', 1.4)
        self.declare_parameter('hip_amplitude_rad', 0.35)
        self.declare_parameter('knee_amplitude_rad', 0.55)
        self.declare_parameter('ankle_amplitude_rad', 0.20)
        self.declare_parameter('arm_amplitude_rad', 0.30)

        urdf_path = self.get_parameter('urdf_path').value
        self.joint_names = self._extract_joint_names(urdf_path)
        self.joint_idx = {name: i for i, name in enumerate(self.joint_names)}

        self.publisher = self.create_publisher(JointState, '/joint_states', 10)
        rate_hz = float(self.get_parameter('rate_hz').value)
        self.dt = 1.0 / rate_hz
        self.phase = 0.0
        self.walk_frequency_hz = float(self.get_parameter('walk_frequency_hz').value)
        self.hip_amp = float(self.get_parameter('hip_amplitude_rad').value)
        self.knee_amp = float(self.get_parameter('knee_amplitude_rad').value)
        self.ankle_amp = float(self.get_parameter('ankle_amplitude_rad').value)
        self.arm_amp = float(self.get_parameter('arm_amplitude_rad').value)

        self.timer = self.create_timer(self.dt, self.publish_joint_state)

        self.get_logger().info(f'Joint state zero publisher started with {len(self.joint_names)} joints.')

    def _extract_joint_names(self, urdf_path: str):
        if not urdf_path:
            self.get_logger().warning('No URDF path provided; publishing empty joint states.')
            return []

        try:
            tree = ET.parse(urdf_path)
            root = tree.getroot()
        except Exception as exc:
            self.get_logger().error(f'Failed to parse URDF: {exc}')
            return []

        names = []
        allowed_types = {'revolute', 'continuous', 'prismatic'}
        for joint in root.findall('joint'):
            joint_type = joint.attrib.get('type', 'fixed')
            if joint_type in allowed_types:
                name = joint.attrib.get('name')
                if name:
                    names.append(name)
        return names

    def _set(self, positions, joint_name, value):
        idx = self.joint_idx.get(joint_name)
        if idx is not None:
            positions[idx] = value

    def publish_joint_state(self):
        self.phase += 2.0 * math.pi * self.walk_frequency_hz * self.dt

        s = math.sin(self.phase)
        s_opposite = -s

        left_hip = self.hip_amp * s
        right_hip = self.hip_amp * s_opposite

        left_knee = self.knee_amp * max(0.0, s)
        right_knee = self.knee_amp * max(0.0, s_opposite)

        left_ankle = -self.ankle_amp * s
        right_ankle = -self.ankle_amp * s_opposite

        left_arm = -self.arm_amp * s
        right_arm = self.arm_amp * s

        positions = [0.0] * len(self.joint_names)

        self._set(positions, 'left_hip_pitch_joint', left_hip)
        self._set(positions, 'right_hip_pitch_joint', right_hip)
        self._set(positions, 'left_hip_roll_joint', 0.08 * s)
        self._set(positions, 'right_hip_roll_joint', -0.08 * s)
        self._set(positions, 'left_knee_joint', left_knee)
        self._set(positions, 'right_knee_joint', right_knee)
        self._set(positions, 'left_ankle_pitch_joint', left_ankle)
        self._set(positions, 'right_ankle_pitch_joint', right_ankle)
        self._set(positions, 'left_ankle_roll_joint', -0.05 * s)
        self._set(positions, 'right_ankle_roll_joint', 0.05 * s)
        self._set(positions, 'left_shoulder_pitch_joint', left_arm)
        self._set(positions, 'right_shoulder_pitch_joint', right_arm)

        msg = JointState()
        msg.header.stamp = self.get_clock().now().to_msg()
        msg.name = self.joint_names
        msg.position = positions
        msg.velocity = []
        msg.effort = []
        self.publisher.publish(msg)


def main(args=None):
    rclpy.init(args=args)
    node = JointStateZeroPublisher()
    rclpy.spin(node)
    node.destroy_node()
    rclpy.shutdown()
