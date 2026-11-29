
import math
import rclpy
from rclpy.node import Node

from geometry_msgs.msg import Twist
from std_msgs.msg import Float64MultiArray


class DiffDrive(Node):

    def __init__(self):
        super().__init__('diff_drive')

        # Parameters - Variant 2
        self.declare_parameter('wheel_radius', 0.1)
        self.declare_parameter('wheel_separation', 0.164)
        self.declare_parameter('max_wheel_speed', 10.0)
        self.declare_parameter('cmd_vel_timeout', 0.5)
        self.declare_parameter('publish_rate', 20.0)

        self.wheel_radius = self.get_parameter(
            'wheel_radius'
        ).value

        self.wheel_separation = self.get_parameter(
            'wheel_separation'
        ).value

        self.max_wheel_speed = self.get_parameter(
            'max_wheel_speed'
        ).value

        self.cmd_vel_timeout = self.get_parameter(
            'cmd_vel_timeout'
        ).value

        self.publish_rate = self.get_parameter(
            'publish_rate'
        ).value

        self.left = 0.0
        self.right = 0.0
        self.last_cmd_time = None

        self.publisher = self.create_publisher(
            Float64MultiArray,
            '/velocity_controller/commands',
            10
        )

        self.subscription = self.create_subscription(
            Twist,
            '/cmd_vel',
            self.cmd_vel_callback,
            10
        )

        self.timer = self.create_timer(
            1.0 / self.publish_rate,
            self.publish_commands
        )

        self.get_logger().info(
            'DiffDrive iniciado - Variante 2'
        )

    def cmd_vel_callback(self, msg):

        v = msg.linear.x
        omega = msg.angular.z

        if not math.isfinite(v) or not math.isfinite(omega):
            self.left = 0.0
            self.right = 0.0
            self.last_cmd_time = None
            return

        left = (
            v - omega * self.wheel_separation / 2
        ) / self.wheel_radius

        right = (
            v + omega * self.wheel_separation / 2
        ) / self.wheel_radius

        if not math.isfinite(left) or not math.isfinite(right):
            self.left = 0.0
            self.right = 0.0
            self.last_cmd_time = None
            return

        # Limit wheel speeds while preserving curvature
        peak = max(abs(left), abs(right))

        if peak > self.max_wheel_speed:
            scale = self.max_wheel_speed / peak
            left *= scale
            right *= scale

        self.left = left
        self.right = right

        self.last_cmd_time = self.get_clock().now()

        self.publish_commands()

    def publish_commands(self):

        if self.last_cmd_time is not None:
            elapsed = (
                self.get_clock().now() - self.last_cmd_time
            ).nanoseconds / 1e9

            if elapsed > self.cmd_vel_timeout or elapsed < 0:
                self.left = 0.0
                self.right = 0.0
                self.last_cmd_time = None

        command = Float64MultiArray()
        command.data = [self.left, self.right]

        self.publisher.publish(command)


def main(args=None):
    rclpy.init(args=args)

    node = DiffDrive()

    try:
        rclpy.spin(node)
    except KeyboardInterrupt:
        pass
    finally:
        node.destroy_node()
        if rclpy.ok():
            rclpy.shutdown()


if __name__ == '__main__':
    main()
