
import os

from ament_index_python.packages import get_package_share_directory
from launch import LaunchDescription
from launch.actions import DeclareLaunchArgument, ExecuteProcess, IncludeLaunchDescription
from launch.launch_description_sources import PythonLaunchDescriptionSource
from launch.substitutions import LaunchConfiguration, PathJoinSubstitution
from launch_ros.actions import Node


def source_maps_dir():

    share = get_package_share_directory("forklift_slam")
    workspace = share.split(os.sep + "install" + os.sep)[0]
    return os.path.join(workspace, "src", "forklift_slam", "maps")


def generate_launch_description():
    control_pkg = get_package_share_directory("forklift_control")
    slam_pkg = get_package_share_directory("forklift_slam")

    default_maps_dir = source_maps_dir()
    os.makedirs(default_maps_dir, exist_ok=True)  # exists before RTAB-Map opens its database

    maps_dir_arg = DeclareLaunchArgument(
        "maps_dir", default_value=default_maps_dir,
        description="Folder where the map database and the 2D map are saved")
    maps_dir = LaunchConfiguration("maps_dir")

    control = IncludeLaunchDescription(
        PythonLaunchDescriptionSource(os.path.join(control_pkg, "launch", "control.launch.py")),
        launch_arguments={
            "world": "warehouse_world_v3_clean_floor.sdf",
            "x": "8.5",
            "y": "6.5",
            "rviz_config": os.path.join(slam_pkg, "rviz", "slam.rviz"),
        }.items(),
    )

    rtabmap = Node(
        package="rtabmap_slam",
        executable="rtabmap",
        name="rtabmap",
        parameters=[
            os.path.join(slam_pkg, "config", "rtab_mapping.yaml"),
            {
                "database_path": PathJoinSubstitution([maps_dir, "rtabmap.db"]),
                "use_sim_time": True,
            },
        ],
        remappings=[
            ("rgb/image", "/camera/image_raw"),
            ("rgb/camera_info", "/camera/camera_info"),
            ("scan", "/scan"),
            ("odom", "/odometry/filtered"),
        ],
        arguments=["-d"], 
        output="screen",
    )

    map_autosave = ExecuteProcess(
        cmd=["bash", "-c", [
            "while true; do sleep 30; "
            "ros2 run nav2_map_server map_saver_cli -f ", maps_dir, "/warehouse "
            "--ros-args -p use_sim_time:=true > /dev/null 2>&1 && echo '[map_autosave] saved'; done",
        ]],
        output="screen",
    )

    teleop = Node(
        package="teleop_twist_keyboard",
        executable="teleop_twist_keyboard",
        prefix="xterm -e",
        parameters=[{"stamped": False}], 
        remappings=[("cmd_vel", "/diff_drive_controller/cmd_vel_unstamped")],
        output="screen",
    )

    ld = LaunchDescription()
    ld.add_action(maps_dir_arg)
    ld.add_action(control)
    ld.add_action(rtabmap)
    ld.add_action(map_autosave)
    ld.add_action(teleop)
    return ld
