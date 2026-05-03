# Warehouse Humanoid ROS2 (Unitree G1)

This is structured for Unitree G1 integration with modular ROS2 nodes.

## Nodes

- `zone_manager`: publishes warehouse zone map from YAML
- `navigator`: publishes route progression (Dock -> Staging -> Picking) and applies reroute on obstruction
- `perception_simulator`: emits synthetic zone events and includes custom obstacle metadata
- `decision_engine`: maps events to status/action decisions
- `visiq_reporter`: logs structured VisiQ-style JSON updates
- `warehouse_visualizer`: publishes RViz marker visualization for zones, route, robot position, and custom obstacles
- `obstacle_interactive_editor`: exposes draggable obstacle handles in RViz and republishes obstacle positions in real time
- `robot_pose_publisher`: publishes TF (`map -> base_link`) from current zone updates
- `g1_command_bridge`: converts decisions into Unitree G1 command intents and estop

## Custom Obstacle Modeling

The simulation defines explicit warehouse obstacles in `config/zones.yaml` under `obstacles`.
These are visualized in RViz as red obstacle markers and injected into perception events with:

- `obstacle_id`
- `obstacle_type`
- `obstacle_position`

This satisfies the requirement to create our own obstacle representation in the prototype.

## RViz Robot Model

The RViz launch includes a mock Unitree G1 URDF (`urdf/unitree_g1_mock.urdf`) shown through `robot_state_publisher`.
You can replace this with the real Unitree G1 URDF/meshes without changing the rest of the prototype pipeline.

## Key Topics

- `/warehouse/current_zone`
- `/warehouse/events`
- `/visiq/updates`
- `/warehouse/markers`
- `/tf`
- `/unitree_g1/command_intent`
- `/unitree_g1/estop`

## Build

```bash
cd warehouse_robot_ws
colcon build --packages-select warehouse_humanoid
```

## Start Program (Windows + Pixi)

From any PowerShell location, run:

```powershell
pixi run --manifest-path C:\pixi_ws --executable powershell -NoProfile -NoExit -Command "& 'C:\pixi_ws\ros2-windows\ros2-windows\setup.ps1'; & 'C:\Users\pc\Desktop\ros2_unitree\warehouse_robot_ws\install\setup.ps1'; ros2 launch warehouse_humanoid simulation_rviz.launch.py"
```

## Run Full Prototype

```bash
source install/setup.bash
ros2 launch warehouse_humanoid simulation.launch.py
```

## Run with RViz2 + Robot Model

```bash
ros2 launch warehouse_humanoid simulation_rviz.launch.py
```

## Move Obstacles Live in RViz

1. Launch `simulation_rviz.launch.py`.
2. In RViz, keep `ObstacleHandles` display enabled.
3. Choose the `Interact` tool and drag the red obstacle handles on the XY plane.
4. The new positions are pushed into `/warehouse/zones` through `/warehouse/obstacles_override`, so perception and reroute logic react immediately.

## Logs for Required Outputs

### Decision Output Logs

This shows:
- If dock is blocked -> `Flag delay event`
- If path obstructed -> `Stop and request reroute`
- If zone check complete -> `Mark zone task complete`

```powershell
pixi run --manifest-path C:\pixi_ws --executable powershell -NoProfile -Command "& 'C:\pixi_ws\ros2-windows\ros2-windows\setup.ps1'; & 'C:\Users\pc\Desktop\ros2_unitree\warehouse_robot_ws\install\setup.ps1'; ros2 topic echo /visiq/updates"
```

### Perception / Event Detection Logs

This shows:
- Obstacle detection (for example blocked dock/path obstruction)
- Object/event triggers (for example pallet present or congestion)

```powershell
pixi run --manifest-path C:\pixi_ws --executable powershell -NoProfile -Command "& 'C:\pixi_ws\ros2-windows\ros2-windows\setup.ps1'; & 'C:\Users\pc\Desktop\ros2_unitree\warehouse_robot_ws\install\setup.ps1'; ros2 topic echo /warehouse/events"
```

Single sample only:

```powershell
pixi run --manifest-path C:\pixi_ws --executable powershell -NoProfile -Command "& 'C:\pixi_ws\ros2-windows\ros2-windows\setup.ps1'; & 'C:\Users\pc\Desktop\ros2_unitree\warehouse_robot_ws\install\setup.ps1'; ros2 topic echo /warehouse/events --once"
```

## G1 Parameters

See `config/g1_params.yaml`:

- `robot_id`
- `command_topic`
- `estop_topic`


