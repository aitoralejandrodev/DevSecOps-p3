import json
import math
import time
import rclpy
from rclpy.node import Node
from geometry_msgs.msg import Twist
from std_msgs.msg import String
from prometheus_client import Counter, Gauge, Histogram, start_http_server

# Ejemplo inicial. TODO 1: definir las demás métricas del README.
MESSAGES = Counter('ros2_messages_total', 'ROS 2 messages received', ['topic'])

LAST_LINEAR_VELOCITY = Gauge('ros2_linear_velocity_mps',
                             'Most recently received linear velocity command in meters per second')

LAST_ANGULAR_VELOCITY = Gauge('ros2_angular_velocity_radps',
                              'Most recently received angular velocity command in radians per second')

INVALID_COMMANDS = Counter(
    'ros2_invalid_commands_total', 'Invalid velocity commands observed')

LAST_COMMAND_TIMESTAMP = Gauge('ros2_last_message_timestamp_seconds',
                               'Unix timestamp of the most recently received velocity command')

COMMAND_CALLBACK_DURATION = Histogram(
    'ros2_callback_duration_seconds', 'Time spent processing a velocity command callback')

BATTERY_PERCENT = Gauge('ros2_robot_battery_percent',
                        'Most recently received valid simulated battery percentage')

ROBOT_ERRORS = Counter('ros2_robot_errors_total',
                       'Increments in the controller error count observed by the monitor')


class RobotMonitor(Node):
    def __init__(self):
        super().__init__('robot_monitor')
        self.previous_errors = None
        self.command_subscription = self.create_subscription(
            Twist, '/cmd_vel', self.command_callback, 10)
        self.status_subscription = self.create_subscription(
            String, '/robot/status', self.status_callback, 10)
        MESSAGES.labels(topic='/cmd_vel')
        MESSAGES.labels(topic='/robot/status')
        # TODO 2: inicializar métricas y estado de seguimiento.

        BATTERY_PERCENT.set(float('nan'))

        start_http_server(8000, addr='127.0.0.1')
        self.get_logger().info('Exporter listening on localhost:8000')

    def command_callback(self, msg):
        MESSAGES.labels(topic='/cmd_vel').inc()
        # TODO 3: instrumentar velocidad, timestamp, comandos inválidos y duración.
        try:
                    MESSAGES.labels(topic='/cmd_vel').inc()

                    linear = msg.linear.x
                    angular = msg.angular.z

                    # These Gauges represent the latest values observed, even if a
                    # value is invalid. The invalid Counter separately identifies
                    # commands that fail controller validation.
                    LINEAR_VELOCITY.set(linear)
                    ANGULAR_VELOCITY.set(angular)
                    LAST_COMMAND_TIMESTAMP.set(time.time())

                    valid = (
                        math.isfinite(linear)
                        and math.isfinite(angular)
                        and abs(linear) <= 1.0
                        and abs(angular) <= 2.0
                    )

                    if not valid:
                        INVALID_COMMANDS.inc()

                finally:
                    elapsed = time.perf_counter() - started
                    COMMAND_CALLBACK_DURATION.observe(elapsed)

    def status_callback(self, msg):
        MESSAGES.labels(topic='/robot/status').inc()
        # TODO 4: validar JSON, actualizar batería y contabilizar errores.
        # Considerar reinicios del controlador y mensajes malformados.


def main(args=None):
    rclpy.init(args=args)
    node = RobotMonitor()
    try:
        rclpy.spin(node)
    except KeyboardInterrupt:
        pass
    finally:
        node.destroy_node()
        if rclpy.ok():
            rclpy.shutdown()
