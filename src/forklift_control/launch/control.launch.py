import os

from ament_index_python.packages import get_package_share_directory
from launch import LaunchDescription
from launch.actions import DeclareLaunchArgument, IncludeLaunchDescription
from launch.launch_description_sources import PythonLaunchDescriptionSource
from launch.substitutions import LaunchConfiguration
from launch_ros.actions import Node


def generate_launch_description():
    gazebo_pkg = get_package_share_directory("forklift_gazebo")
    control_pkg = get_package_share_directory("forklift_control")

    rviz_config_arg = DeclareLaunchArgument(
        "rviz_config", default_value=os.path.join(control_pkg, "rviz", "control.rviz"))

    sim = IncludeLaunchDescription(
        PythonLaunchDescriptionSource(os.path.join(gazebo_pkg, "launch", "sim_bring_up.launch.py")),
        launch_arguments={
            "model": os.path.join(control_pkg, "urdf", "forklift_control.urdf.xacro"),
            "fake_joint_states": "false",  # joint_state_broadcaster publishes /joint_states now
            "rviz_config": LaunchConfiguration("rviz_config"),
        }.items(),
    )

    joint_state_broadcaster = Node(
            package="controller_manager",
            executable="spawner",
            arguments=["joint_state_broadcaster", "--controller-manager", "/controller_manager"],
            output="screen",
        )
 
    diff_drive_controller = Node(
            package="controller_manager",
            executable="spawner",
            arguments=["diff_drive_controller", "--controller-manager", "/controller_manager"],
            output="screen",
        )
 
    fork_controller = Node(
            package="controller_manager",
            executable="spawner",
            arguments=["fork_controller", "--controller-manager", "/controller_manager"],
            output="screen",
        )
    ekf = Node(
        package="robot_localization",
        executable="ekf_node",
        name="ekf_filter_node",
        parameters=[os.path.join(control_pkg, "config", "ekf.yaml")],
        output="screen",
    )

    ld = LaunchDescription()
    ld.add_action(rviz_config_arg)
    ld.add_action(sim)
    ld.add_action(joint_state_broadcaster)
    ld.add_action(diff_drive_controller)
    ld.add_action(fork_controller)
    ld.add_action(ekf)
    return ld
