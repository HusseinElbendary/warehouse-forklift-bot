import os

from launch import LaunchDescription
from launch_ros.actions import Node
from ament_index_python.packages import get_package_share_directory
from launch_ros.parameter_descriptions import ParameterValue

from launch.actions import DeclareLaunchArgument, ExecuteProcess, SetEnvironmentVariable
from launch.conditions import IfCondition
from launch.substitutions import Command, LaunchConfiguration, PathJoinSubstitution


def generate_launch_description():

    # allow Gazebo find system plugins installed by ROS packages (e.g. gz_ros2_control).
    gz_plugin_path = SetEnvironmentVariable(
            name='IGN_GAZEBO_SYSTEM_PLUGIN_PATH',
            value=os.environ.get('IGN_GAZEBO_SYSTEM_PLUGIN_PATH', '') +
                  ':' + os.environ.get('LD_LIBRARY_PATH', '')
        )

    gazebo_pkg = get_package_share_directory("forklift_gazebo")
    description_pkg = get_package_share_directory("forklift_description")

    # ---------- Arguments (other packages can override these) ----------
    world_arg = DeclareLaunchArgument("world", default_value="warehouse_world_v3_clean_floor.sdf",
                                      description="World file name inside forklift_gazebo/worlds")
    model_arg = DeclareLaunchArgument("model",
                                      default_value=os.path.join(description_pkg, "urdf", "forklift.urdf.xacro"),
                                      description="Top-level robot xacro to spawn")
    x_arg = DeclareLaunchArgument("x", default_value="8.5")
    y_arg = DeclareLaunchArgument("y", default_value="6.5")
    z_arg = DeclareLaunchArgument("z", default_value="0.02")
    yaw_arg = DeclareLaunchArgument("yaw", default_value="0.0")
    rviz_arg = DeclareLaunchArgument("rviz", default_value="true")

    #joint state since there is no state broadcaster yet
    fake_js_arg = DeclareLaunchArgument("fake_joint_states", default_value="true")

    rviz_config_arg = DeclareLaunchArgument("rviz_config",
                                            default_value=os.path.join(description_pkg, "rviz", "display.rviz"))

    world = LaunchConfiguration("world")
    model = LaunchConfiguration("model")
    # -------------------------------------------------------------------

    robot_description = ParameterValue(Command(["xacro ", model]), value_type=str)

    robot_state_publisher = Node(
                package='robot_state_publisher',
                executable='robot_state_publisher',
                parameters=[{
                    'robot_description': robot_description,
                    'use_sim_time': True,
                }],
                output='screen'
            )
    joint_state_publisher = Node(
                package='joint_state_publisher',
                executable='joint_state_publisher',
                parameters=[{'use_sim_time': True}],
                condition=IfCondition(LaunchConfiguration("fake_joint_states")),
            )
    rviz = Node(
                package='rviz2',
                executable='rviz2',
                arguments=["-d", LaunchConfiguration("rviz_config")],
                parameters=[{'use_sim_time': True}],
                condition=IfCondition(LaunchConfiguration("rviz")),
            )

    world_file = PathJoinSubstitution([gazebo_pkg, "worlds", world])
    ign = ExecuteProcess(cmd=["ign", "gazebo", world_file, "-r"], output="screen")

    robot_spawn = Node(
            package="ros_gz_sim",
            executable="create",
            arguments=[
                "-name", "forklift_bot",
                "-topic", "robot_description",
                "-x", LaunchConfiguration("x"),
                "-y", LaunchConfiguration("y"),
                "-z", LaunchConfiguration("z"),
                "-Y", LaunchConfiguration("yaw"),
            ],
            output="screen",
        )

    bridge = Node(
            package="ros_gz_bridge",
            executable="parameter_bridge",
            parameters=[{"config_file": os.path.join(gazebo_pkg, "config", "bridge.yaml")}],
            output="screen",
        )

    ld = LaunchDescription()
    # arguments must be added first, before anything that reads them
    ld.add_action(world_arg)
    ld.add_action(model_arg)
    ld.add_action(x_arg)
    ld.add_action(y_arg)
    ld.add_action(z_arg)
    ld.add_action(yaw_arg)
    ld.add_action(rviz_arg)
    ld.add_action(fake_js_arg)
    ld.add_action(rviz_config_arg)

    ld.add_action(gz_plugin_path)
    ld.add_action(ign)
    ld.add_action(robot_state_publisher)
    ld.add_action(joint_state_publisher)
    ld.add_action(robot_spawn)
    ld.add_action(bridge)
    ld.add_action(rviz)

    return ld
