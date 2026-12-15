
import os

import yaml
from ament_index_python.packages import get_package_share_directory
from launch import LaunchDescription
from launch_ros.actions import Node

WORLD = "warehouse" 


def generate_launch_description():
    pkg = get_package_share_directory("forklift_nav")
    config = os.path.join(pkg, "config", "moving_obstacles.yaml")
    model = os.path.join(pkg, "models", "obstacle_cylinder.sdf")

    with open(config) as f:
        params = yaml.safe_load(f)["moving_obstacles_driver"]["ros__parameters"]
    names = params["obstacles"]

    ld = LaunchDescription()

    for name in names:
        ob = params[name]
        ld.add_action(Node(
            package="ros_gz_sim",
            executable="create",
            output="screen",
            arguments=["-name", name, "-file", model,
                       "-x", str(ob["x"]), "-y", str(ob["y"]), "-z", "0.0",
                       "-Y", str(ob["yaw"])],
        ))


    ld.add_action(Node(
        package="ros_gz_bridge",
        executable="parameter_bridge",
        name="obstacle_bridge",
        output="screen",
        arguments=[f"/model/{name}/cmd_vel@geometry_msgs/msg/Twist]ignition.msgs.Twist"
                   for name in names]
        + [f"/world/{WORLD}/dynamic_pose/info@tf2_msgs/msg/TFMessage[ignition.msgs.Pose_V"],
        remappings=[(f"/world/{WORLD}/dynamic_pose/info", "/obstacles/world_poses")],
    ))

    ld.add_action(Node(
        package="forklift_nav",
        executable="moving_obstacles_driver",
        output="screen",
        parameters=[config, {"use_sim_time": True}],
    ))

    return ld
