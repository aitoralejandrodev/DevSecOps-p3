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
    'ros2_callback_duration_seconds', 'Time spent processing a velocity command callback',
    buckets=tuple(i * 1e-6 for i in range(4, 30, 1))
)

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
        LAST_LINEAR_VELOCITY.set(float('nan'))
        LAST_ANGULAR_VELOCITY.set(float('nan'))
        LAST_COMMAND_TIMESTAMP.set(float('nan'))
        BATTERY_PERCENT.set(float('nan'))

        start_http_server(8000, addr='127.0.0.1')
        self.get_logger().info('Exporter listening on localhost:8000')

    def command_callback(self, msg):
        MESSAGES.labels(topic='/cmd_vel').inc()
        # TODO 3: instrumentar velocidad, timestamp, comandos inválidos y duración.

        start = time.perf_counter()

        linear = msg.linear.x
        angular = msg.angular.z

        # These Gauges represent the latest values observed, even if a
        # value is invalid. The invalid Counter separately identifies
        # commands that fail controller validation.
        LAST_LINEAR_VELOCITY.set(linear)
        LAST_ANGULAR_VELOCITY.set(angular)
        LAST_COMMAND_TIMESTAMP.set(time.time())

        valid = (
            math.isfinite(linear)
            and math.isfinite(angular)
            and abs(linear) <= 1.0
            and abs(angular) <= 2.0
        )

        if not valid:
            INVALID_COMMANDS.inc()

        elapsed = time.perf_counter() - start
        COMMAND_CALLBACK_DURATION.observe(elapsed)

    def status_callback(self, msg):
        MESSAGES.labels(topic='/robot/status').inc()
        # TODO 4: validar JSON, actualizar batería y contabilizar errores.
        # Considerar reinicios del controlador y mensajes malformados.

        try:
            status = json.loads(msg.data)
        except (json.JSONDecodeError, TypeError):
            self.get_logger().warning('Ignoring malformed robot status JSON')
            return

        if not isinstance(status, dict):
            self.get_logger().warning('Ignoring robot status that is not a JSON object')
            return

        battery = status.get('battery')
        errors = status.get('errors')

        valid_battery = (
            isinstance(battery, (int, float))
            and not isinstance(battery, bool)
            and math.isfinite(battery)
            and 0.0 <= battery <= 100.0
        )
        valid_errors = (
            isinstance(errors, int)
            and not isinstance(errors, bool)
            and errors >= 0
        )

        if not valid_battery or not valid_errors:
            self.get_logger().warning(
                'Ignoring robot status with missing or invalid fields'
            )
            return

        BATTERY_PERCENT.set(battery)

        if self.previous_errors is None:
            # First sample is a baseline; it does not increment counter of errors
            self.previous_errors = errors
        elif errors >= self.previous_errors:
            # Count only increases
            increase = errors - self.previous_errors
            if increase > 0:
                ROBOT_ERRORS.inc(increase)
            self.previous_errors = errors
        else:
            # A lower controller count indicates a reset/restart
            self.get_logger().info(
                'Controller error count decreased; treating it as a reset'
            )
            self.previous_errors = errors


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
