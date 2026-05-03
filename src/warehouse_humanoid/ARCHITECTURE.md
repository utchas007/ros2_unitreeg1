# Architecture Note: Unitree G1 Warehouse ROS2 Prototype

## 1) Purpose and Scope

This prototype demonstrates a ROS2-based autonomy and reporting stack for a Unitree G1 operating in warehouse dock workflows. The goal is to prove clean modularity for:

- zone-to-zone movement (`Dock -> Staging -> Picking`)
- detection of operational conditions (congestion, pallet presence, obstruction)
- rule-based decision output for operations and visibility systems

The current implementation is simulation-first and intentionally keeps hardware coupling in one bridge node so the same decision/reporting stack can run in simulation or on real robots.

## 2) Node Architecture

Package: `warehouse_humanoid`

- `zone_manager`
  - Loads zone definitions from `config/zones.yaml`
  - Publishes canonical zone metadata on `/warehouse/zones`
- `navigator`
  - Publishes route progression on `/warehouse/current_zone`
  - Represents high-level zone progression logic
- `perception_simulator`
  - Subscribes to current zone
  - Publishes simulated events on `/warehouse/events`
- `decision_engine`
  - Subscribes to events
  - Applies rules (`Dock Congestion`, `Path Obstructed`, `Zone Clear`, etc.)
  - Publishes structured decision updates on `/visiq/updates`
- `visiq_reporter`
  - Subscribes to `/visiq/updates`
  - Logs JSON output in visibility-platform format
- `g1_command_bridge`
  - Hardware abstraction node for Unitree G1
  - Subscribes to `/visiq/updates`
  - Publishes command intents and estop signals (`/unitree_g1/command_intent`, `/unitree_g1/estop`)

This separation avoids hardcoded monolith behavior and allows each concern (navigation, perception, policy, reporting, hardware) to evolve independently.

## 3) Data and Interface Design

The primary integration contract is JSON payloads on ROS topics. Example output:

```json
{
  "robot_id": "unitree_g1_01",
  "zone": "Dock",
  "status": "Blocked",
  "event": "Dock Congestion",
  "action": "Flag delay event",
  "severity": "High",
  "timestamp": "2026-05-03T14:30:00+00:00"
}
```

Benefits of this interface style:

- stable cross-team contract (robotics, operations, dashboard)
- easy downstream ingestion by API, MQTT, Kafka, or webhook bridges
- simple replay/testing from recorded topic data

## 4) Scaling to Multiple Robots

To scale from one G1 to fleet operations:

- run one identical node stack per robot namespace (for example `/g1_01/*`, `/g1_02/*`)
- assign unique `robot_id`, mission queue, and zone-task allocations
- introduce a fleet manager service for global scheduling and conflict resolution

Recommended additions:

- `fleet_manager` node for dispatch and resource locking (dock lane ownership)
- centralized event store for audit/replay
- heartbeat/status topic for online/offline robot health

Because logic is modular, multi-robot scaling is mostly orchestration and namespace management rather than rewriting node internals.

## 5) WMS / ERP Integration

Integration pattern:

- Subscribe to `/visiq/updates`
- Transform robot events into business events
- Push to WMS/ERP endpoints

Examples:

- `Dock Congestion` -> delay flag on inbound shipment workflow
- `Path Obstructed` -> temporary route lock in operations system
- `Zone Complete` -> task completion confirmation in WMS

Typical transport options:

- REST API gateway
- MQTT (lightweight edge)
- Kafka (high-volume event streaming)
- Webhooks for event fanout

The prototype already emits structured payloads needed for this integration; only a connector/adapter service is required.

## 6) Real-Time Dashboard (VisiQ-style)

A dashboard service can consume `/visiq/updates` directly or via backend API stream and show:

- robot location/zone
- current status (`Blocked`, `Stopped`, `Complete`)
- active event and severity
- timeline of decisions with UTC timestamps

For production, include:

- websocket stream for low-latency UI updates
- per-zone heatmaps for congestion analytics
- alerting thresholds (for example blocked > N minutes)

## 7) Real Deployment Challenges

Key risks to manage in production rollout:

- latency and network drops (warehouse Wi-Fi dead zones)
- safety near workers and forklifts (E-stop policies, fail-safe states)
- false positives/negatives in perception
- map drift and localization error
- edge-case congestion dynamics (moving obstacles, temporary barriers)
- battery constraints and charging logistics
- command arbitration between autonomy and manual override

Mitigations:

- degrade-to-safe behavior in bridge/controller layer
- QoS and retry strategy for critical topics
- local buffering when disconnected
- periodic calibration and map validation
- simulation + staged live validation with safety monitors

## 8) Why This Meets the Prototype Goal

This ROS2 prototype is not a hardcoded script. It is a modular node graph with explicit contracts, configurable zones, rule-driven decisions, and a Unitree G1 abstraction boundary. It demonstrates end-to-end behavior now and supports low-risk migration to real hardware and enterprise integrations later.
