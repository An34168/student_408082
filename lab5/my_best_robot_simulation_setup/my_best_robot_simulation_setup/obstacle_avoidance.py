import math
import time

import rclpy
from rclpy.node import Node
from rclpy.qos import qos_profile_sensor_data
from geometry_msgs.msg import Twist
from sensor_msgs.msg import LaserScan


class ObstacleAvoidance(Node):

    def __init__(self):
        super().__init__('obstacle_avoidance')

        self.publisher = self.create_publisher(
            Twist, '/cmd_vel', 10
        )

        self.create_subscription(
            LaserScan,
            '/scan',
            self.scan_callback,
            qos_profile_sensor_data
        )

        self.safe_distance = 0.60
        self.linear_speed = 0.10
        self.angular_speed = 0.25

        self.turn_direction = 0
        self.last_scan = None
        self.mode = ''

        self.timer = self.create_timer(
            0.2, self.check_sensor
        )

        self.get_logger().info(
            'Obstacle avoidance started'
        )

    def set_mode(self, mode):
        if self.mode != mode:
            self.mode = mode
            self.get_logger().info(mode)

    def sector_distance(self, msg, start, end):
        distances = []

        for i, distance in enumerate(msg.ranges):
            angle = math.degrees(
                msg.angle_min + i * msg.angle_increment
            )

            if start <= angle <= end:
                if distance == math.inf:
                    distances.append(msg.range_max)
                elif (
                    math.isfinite(distance)
                    and msg.range_min <= distance <= msg.range_max
                ):
                    distances.append(distance)

        return min(distances) if distances else None

    def scan_callback(self, msg):
        self.last_scan = time.monotonic()

        cmd = Twist()

        front = self.sector_distance(msg, -30, 30)
        left = self.sector_distance(msg, 30, 120)
        right = self.sector_distance(msg, -120, -30)

        if front is None or left is None or right is None:
            self.publisher.publish(cmd)
            return

        if front < self.safe_distance or (
            self.turn_direction != 0 and front < 0.75
        ):
            self.set_mode('AVOIDING OBSTACLE')

            if self.turn_direction == 0:
                self.turn_direction = 1 if left >= right else -1

            cmd.angular.z = (
                self.angular_speed * self.turn_direction
            )

        else:
            self.turn_direction = 0
            self.set_mode('MOVING FORWARD')
            cmd.linear.x = self.linear_speed

        self.publisher.publish(cmd)

    def check_sensor(self):
        if (
            self.last_scan is None
            or time.monotonic() - self.last_scan > 1.0
        ):
            self.set_mode('WAITING FOR LIDAR')
            self.publisher.publish(Twist())


def main(args=None):
    rclpy.init(args=args)
    node = ObstacleAvoidance()

    try:
        rclpy.spin(node)
    except KeyboardInterrupt:
        pass
    finally:
        if rclpy.ok():
            node.publisher.publish(Twist())

        node.destroy_node()

        if rclpy.ok():
            rclpy.shutdown()


if __name__ == '__main__':
    main()
