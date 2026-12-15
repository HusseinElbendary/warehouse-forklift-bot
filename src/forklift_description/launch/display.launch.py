import os

from launch import LaunchDescription
from launch.substitutions import Command
from launch_ros.actions import Node
from launch_ros.parameter_descriptions import ParameterValue
from ament_index_python.packages import get_package_share_directory
from launch.actions import DeclareLaunchArgument

def generate_launch_description():


    pkg = get_package_share_directory("forklift_description")
    urdf_file = os.path.join(pkg,"urdf","forklift.urdf.xacro")
    default_rviz = os.path.join(pkg,"rviz","display.rviz")

    model = DeclareLaunchArgument("model", default_value=urdf_file,
                              description="xacro file to load"),
    
    rviz_config = DeclareLaunchArgument("rviz_config", default_value=default_rviz),
 

    robot_description = ParameterValue(
            Command(['xacro ', model]),
            value_type=str
        )
    
    robot_state_publisher = Node(
                package='robot_state_publisher',
                executable='robot_state_publisher',
                parameters=[{
                    'robot_description': robot_description
                }],
                output='screen'
            )
    joint_state_publisher = Node(
                package='joint_state_publisher',
                executable='joint_state_publisher'
            )
    rviz = Node(
                package='rviz2',
                executable='rviz2',
                arguments=["-d", rviz_config],
            )
    
    ld = LaunchDescription()
    ld.add_action(model)
    ld.add_action(rviz_config)
    ld.add_action(robot_state_publisher)
    ld.add_action(joint_state_publisher)
    ld.add_action(rviz)