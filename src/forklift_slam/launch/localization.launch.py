
import os

from ament_index_python.packages import get_package_share_directory
from launch import LaunchDescription
from launch.actions import DeclareLaunchArgument, IncludeLaunchDescription
from launch.launch_description_sources import PythonLaunchDescriptionSource
from launch.substitutions import LaunchConfiguration
from launch_ros.actions import Node


def source_maps_dir():

    share = get_package_share_directory("forklift_slam")
    workspace = share.split(os.sep + "install" + os.sep)[0]
    return os.path.join(workspace, "src", "forklift_slam", "maps")


def generate_launch_description():
    control_pkg = get_package_share_directory("forklift_control")
    slam_pkg = get_package_share_directory("forklift_slam")
    maps_dir = source_maps_dir()  # same folder mapping.launch.py saves to

    # ---------- Arguments ----------
    map_yaml_arg = DeclareLaunchArgument(
        "map_yaml", default_value=os.path.join(maps_dir, "warehouse.yaml"),
        description="Saved occupancy grid (yaml next to its pgm)")
    database_path_arg = DeclareLaunchArgument(
        "database_path", default_value=os.path.join(maps_dir, "rtabmap.db"),
        description="RTAB-Map database saved during the same mapping run")
    rviz_config_arg = DeclareLaunchArgument(
        "rviz_config", default_value=os.path.join(slam_pkg, "rviz", "slam_loc.rviz"))

    control = IncludeLaunchDescription(
        PythonLaunchDescriptionSource(os.path.join(control_pkg, "launch", "control.launch.py")),
        launch_arguments={
            "world": "warehouse_world_v3_clean_floor.sdf",
            "x": "8.5",
            "y": "6.5",
            "rviz_config": LaunchConfiguration("rviz_config"),
        }.items(),
    )

    # ---------- RTAB-Map: localization only, adds nothing to the map ----------
    rtabmap = Node(
        package="rtabmap_slam",
        executable="rtabmap",
        name="rtabmap",
        parameters=[
            os.path.join(slam_pkg, "config", "rtab_localization.yaml"),
            {"database_path": LaunchConfiguration("database_path"), "use_sim_time": True},
        ],
        remappings=[
            ("rgb/image", "/camera/image_raw"),
            ("rgb/camera_info", "/camera/camera_info"),
            ("scan", "/scan"),
            ("odom", "/odometry/filtered"),
            ("map", "/rtabmap/grid_map"),  # the saved pgm owns /map
        ],
        output="screen",
        # NO "-d" here: it would delete the database we want to load
    )

    # ---------- Saved 2D map on /map ----------
    map_server = Node(
        package="nav2_map_server",
        executable="map_server",
        name="map_server",
        parameters=[{
            "yaml_filename": LaunchConfiguration("map_yaml"),
            "frame_id": "map",
            "use_sim_time": True,
        }],
        output="screen",
    )

    map_lifecycle_manager = Node(
        package="nav2_lifecycle_manager",
        executable="lifecycle_manager",
        name="lifecycle_manager_map",
        parameters=[{"use_sim_time": True, "autostart": True, "node_names": ["map_server"]}],
        output="screen",
    )

    ld = LaunchDescription()
    ld.add_action(map_yaml_arg)
    ld.add_action(database_path_arg)
    ld.add_action(rviz_config_arg)
    ld.add_action(control)
    ld.add_action(rtabmap)
    ld.add_action(map_server)
    ld.add_action(map_lifecycle_manager)
    return ld
