# Consultas PromQL (completar)

| Objetivo | Consulta | Interpretación |
|---|---|---|
| Disponibilidad | `up{job="ros2_robot"}` | Devuele **1** si ros2_robot esta correcto, **0** en caso contrario |
| Mensajes acumulados | `ros2_messages_total` | Los mensajes totales enviados, prometheus los clasifica por tópico |
| Frecuencia de comandos (1 min) | `rate(ros2_messages_total[1m])` | Frecuencia de comandos en el ultimo minuto |
| Velocidad lineal y angular | `ros2_linear_velocity_mps` y `ros2_angular_velocity_radps` | Ultimo valor observado de cada medida |
| Comandos inválidos (1 min) | `increase(ros2_invalid_commands_total[1m])` | Cantidad de comandos inváliddos en el ultimo minuto |
| Batería | `ros2_robot_battery_percent` | Ultimo valor de bateria observado |
| Tiempo desde último comando | `time() - ros2_last_message_timestamp_seconds` | Tiempo desde el último comando |
| Errores | `ros2_robot_errors_total` | Total de errores |
| Percentil 95 del callback | `histogram_quantile(0.95, sum by (le) (rate(ros2_callback_duration_seconds_bucket[1m])))` | Estimacion del tiempo en el que se completan el 95% de los comandos |
| Duración media del callback | `ros2_callback_duration_seconds_sum / ros2_callback_duration_seconds_count` | Duracion media del tiempo de ejecucion del callback |
