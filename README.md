# Autonomous Forklift Robot (ROS 2)

A differential-drive forklift robot that maps a warehouse, localizes itself in the saved map,
and drives autonomously to a goal while replanning around moving obstacles. Built with
ROS 2 Humble and Ignition Gazebo.

> 📹 Demo video: _coming soon_ · 📄 Technical report: _coming soon_

---

## 1. About the robot

### The base idea

This project started as my graduation project for the *Robotics for Professionals* diploma.

It is an autonomous forklift for warehouses. The robot drives on two powered wheels, rests on
two passive casters and carries a fork that lifts. It sees the world through a 2D LiDAR, a
camera and an IMU, and tracks its own motion from wheel encoders.

The robot works in two stages. First it maps the warehouse: it is driven through the
environment while it builds and saves a map. Once the map exists, it can localize itself in
that map at any time and navigate autonomously to goal poses.

Throughout both stages it fuses wheel odometry with the IMU for a stable estimate of its own
motion. When it plans a route, it checks the full forklift footprint, so it avoids gaps it
cannot fit through, and it can reverse into spots that are only reachable backwards. When a
moving obstacle blocks its path, it slows down, replans and continues to the goal.

It lives in a warehouse I built for it: long plain corridors, mirrored rooms, narrow gaps,
storage racks, workshops, loading areas and floors of different colours. These are the places
where a robot most easily loses track of where it is.

### Where I'm taking it

The next goal is to turn the robot into a working pallet-handling forklift:

- **Find and identify packages:** drive to a package and recognise which one it is.
- **Dock with pallets:** line the fork up with the pallet pockets and insert it precisely.
- **Pick up and deliver:** lift the pallet, carry it to its destination and set it down.
- **Warehouse control UI:** a warehouse management interface where an operator can click a
  location to send the robot there, or drag a package from one place to another and have the
  robot carry out the move.

---

## 2. Project goals and progress

### ✅ Robot model and sensors
Parameterised XACRO forklift with two drive wheels, two passive casters and a lifting fork,
equipped with a 2D LiDAR, a camera and an IMU with realistic noise.

### Warehouse world
Custom SDF warehouse with walls, racks and machinery, long featureless corridors, mirrored
rooms, floor zones in different textures and moving obstacles.
- [ ] Narrow passages

### Control and state estimation
ros2_control with a differential drive controller, and an EKF that fuses wheel odometry with
the IMU into a stable `odom → base_link` estimate.
- [ ] Noisy wheel joint states (simulated encoders) feeding the odometry

### ✅ Mapping and localization
Builds and saves a map of the warehouse with RTAB-Map, then localizes in the saved map.

### ✅ Autonomous navigation
Nav2 drives the robot to goal poses using its full footprint, reverses when needed, and
replans around moving obstacles.

### Planned features
- [ ] Find and identify packages
- [ ] Dock the fork into pallets
- [ ] Pick up, transport and drop off pallets
- [ ] Warehouse UI: click a location to send the robot there
- [ ] Warehouse UI: drag a package to a new location to create a transport task

---

## 3. Installation

These steps assume ROS 2 Humble and Ignition Gazebo Fortress are already installed.

**1. Clone the repository**

```bash
git clone https://github.com/<user>/<repo>.git ~/ros2_ws
cd ~/ros2_ws
```

**2. Install the required ROS 2 packages**

```bash
sudo apt install -y \
  ros-humble-ros-gz-bridge ros-humble-ros-gz-sim ros-humble-gz-ros2-control \
  ros-humble-ros2-controllers ros-humble-robot-localization \
  ros-humble-rtabmap-ros ros-humble-navigation2 ros-humble-xacro \
  ros-humble-teleop-twist-keyboard xterm
```

Or let rosdep resolve them from the package manifests:

```bash
rosdep install --from-paths src --ignore-src -r -y
```

**3. Build and source the workspace**

```bash
colcon build --symlink-install
source install/setup.bash
```

### Running

Each launch file starts everything below it, so only one command is needed per stage.

```bash
# 1. Map the warehouse: drive with the keyboard in the xterm window that opens.
#    The map is saved to src/forklift_slam/maps as you drive.
ros2 launch forklift_slam mapping.launch.py

# 2. Navigate in the saved map: send goals with "2D Goal Pose" in RViz.
ros2 launch forklift_nav navigation.launch.py

# Optional, in a second terminal: add moving obstacles.
ros2 launch forklift_nav moving_obstacles.launch.py
```

The lower layers can also be run on their own:

| Command | What it starts |
|---|---|
| `ros2 launch forklift_description display.launch.py` | The model in RViz only |
| `ros2 launch forklift_gazebo sim_bring_up.launch.py` | Gazebo, the warehouse and the robot |
| `ros2 launch forklift_control control.launch.py` | The above plus controllers and the EKF |
| `ros2 launch forklift_slam localization.launch.py` | The above plus localization in the saved map |

---

## 4. Architecture

The system is built as a stack of layers, each one consuming the output of the layer below
it. At the bottom, Ignition Gazebo simulates the warehouse and the forklift, and its sensor
data is bridged into ROS 2. Above that, ros2_control drives the wheels and turns the wheel
encoder readings into odometry, and an EKF fuses this odometry with the IMU to give a smooth,
reliable estimate of how the robot is moving.

On top of this motion estimate, RTAB-Map uses the LiDAR and camera to build a map of the
warehouse and, once the map exists, to keep the robot localized in it. Nav2 sits at the top:
it plans a route on the map with the forklift's full footprint in mind, follows it, and
replans around obstacles. Its velocity commands go back down to the wheel controller, which
closes the loop.

### Packages

The workspace is split into layers. Each package builds on the one before it and reuses its
files instead of copying them.

| Package | Contents |
|---|---|
| `forklift_description` | URDF/xacro model: body, wheels, casters, fork, LiDAR, camera, IMU |
| `forklift_gazebo` | Warehouse worlds, robot spawning and the Gazebo ↔ ROS 2 bridge |
| `forklift_control` | ros2_control (diff drive + fork controllers) and the EKF |
| `forklift_slam` | RTAB-Map mapping and localization, and the saved maps |
| `forklift_nav` | Nav2 setup, behavior tree and the moving-obstacle node |

### Data flow

```
 ┌──────────────────────────────────────────────────────────────┐
 │  NAVIGATION            Nav2                                  │
 │  plan with full footprint · follow path · replan             │
 └───────────────┬──────────────────────────────▲───────────────┘
                 │ velocity commands            │ map, map → odom
 ┌───────────────│──────────────────────────────┴───────────────┐
 │  SLAM / LOCALIZATION   RTAB-Map                              │
 │  LiDAR aligns scans · camera finds loop closures             │
 └───────────────│──────────────────────────────▲───────────────┘
                 │                              │ odom → base_link
 ┌───────────────│──────────────────────────────┴───────────────┐
 │  STATE ESTIMATION      EKF (robot_localization)              │
 │  fuses wheel odometry + IMU                                  │
 └───────────────│──────────────────────────────▲───────────────┘
                 │                              │ wheel odometry, IMU
 ┌───────────────▼──────────────────────────────┴───────────────┐
 │  CONTROL               ros2_control · diff_drive_controller  │
 │  velocity → wheel speeds · joint states → odometry           │
 └───────────────┬──────────────────────────────▲───────────────┘
                 │ wheel commands               │ joint states, sensors
 ┌───────────────▼──────────────────────────────┴───────────────┐
 │  SIMULATION            Ignition Gazebo + ros_gz_bridge       │
 │  warehouse world · forklift · LiDAR · camera · IMU           │
 └──────────────────────────────────────────────────────────────┘
```

**TF tree:** `map` → `odom` → `base_link` → sensor frames
(RTAB-Map publishes `map → odom`, the EKF publishes `odom → base_link`.)

---

## Credits

Built with ROS 2, Gazebo, ros2_control, robot_localization, RTAB-Map and Nav2.
