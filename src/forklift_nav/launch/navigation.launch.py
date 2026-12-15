
import os

from ament_index_python.packages import get_package_share_directory
from launch import LaunchDescription
from launch.actions import IncludeLaunchDescription
from launch.launch_description_sources import PythonLaunchDescriptionSource
from launch_ros.actions import Node



def generate_launch_description():
    slam_pkg = get_package_share_directory("forklift_slam")
    nav_pkg = get_package_share_directory("forklift_nav")

    params = os.path.join(nav_pkg, "config", "nav2.yaml")
    sim_time = {"use_sim_time": True}

    lattice_primitives = os.path.join(
        get_package_share_directory("nav2_smac_planner"),
        "sample_primitives", "5cm_resolution", "0.5m_turning_radius", "diff", "output.json")

    # ---------- Localization (sim + control + EKF + RTAB-Map + /map) ----------
    localization = IncludeLaunchDescription(
        PythonLaunchDescriptionSource(os.path.join(slam_pkg, "launch", "localization.launch.py")),
        launch_arguments={
            "rviz_config": os.path.join(nav_pkg, "rviz", "navigation.rviz"),
        }.items(),
    )

    # ---------- Nav2 servers ----------
    controller_server = Node(
        package="nav2_controller",
        executable="controller_server",
        parameters=[params, sim_time],
        output="screen",
    )

    planner_server = Node(
        package="nav2_planner",
        executable="planner_server",
        name="planner_server",
        parameters=[params, sim_time, {"GridBased.lattice_filepath": lattice_primitives}],
        output="screen",
    )

    behavior_server = Node(
        package="nav2_behaviors",
        executable="behavior_server",
        name="behavior_server",
        parameters=[params, sim_time],
        output="screen",
    )

    bt_navigator = Node(
        package="nav2_bt_navigator",
        executable="bt_navigator",
        name="bt_navigator",
        parameters=[
            params, sim_time,
            {"default_nav_to_pose_bt_xml": os.path.join(nav_pkg, "config", "bt_navigate_to_pose_tight.xml")},
        ],
        output="screen",
    )

    velocity_smoother = Node(
        package="nav2_velocity_smoother",
        executable="velocity_smoother",
        name="velocity_smoother",
        parameters=[params, sim_time],
        output="screen",
    )

    navigation_lifecycle_manager = Node(
        package="nav2_lifecycle_manager",
        executable="lifecycle_manager",
        name="lifecycle_manager_navigation",
        parameters=[{
            "use_sim_time": True,
            "autostart": True,
            "node_names": ["controller_server", "planner_server", "behavior_server",
                           "bt_navigator", "velocity_smoother"],
        }],
        output="screen",
    )

    # ---------- Safety: hard stop before the wheels ----------
    collision_monitor = Node(
        package="nav2_collision_monitor",
        executable="collision_monitor",
        name="collision_monitor",
        parameters=[params, sim_time],
        output="screen",
    )

    safety_lifecycle_manager = Node(
        package="nav2_lifecycle_manager",
        executable="lifecycle_manager",
        name="lifecycle_manager_safety",
        parameters=[{"use_sim_time": True, "autostart": True, "node_names": ["collision_monitor"]}],
        output="screen",
    )

    ld = LaunchDescription()
    ld.add_action(localization)
    ld.add_action(controller_server)
    ld.add_action(planner_server)
    ld.add_action(behavior_server)
    ld.add_action(bt_navigator)
    ld.add_action(velocity_smoother)
    ld.add_action(navigation_lifecycle_manager)
    ld.add_action(collision_monitor)
    ld.add_action(safety_lifecycle_manager)
    return ld
