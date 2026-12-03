
import os
import xacro

from ament_index_python.packages import get_package_share_directory

from launch import LaunchDescription
from launch.actions import (
    DeclareLaunchArgument,
    IncludeLaunchDescription,
    RegisterEventHandler,
    OpaqueFunction
)
from launch.conditions import IfCondition
from launch.event_handlers import OnProcessExit
from launch.launch_description_sources import PythonLaunchDescriptionSource
from launch.substitutions import LaunchConfiguration
from launch_ros.actions import Node


def generate_launch_description():

    pkg = get_package_share_directory(
        'my_best_robot_simulation_setup'
    )

    gz_pkg = get_package_share_directory('ros_gz_sim')

    world = os.path.join(
        pkg, 'worlds', 'lab5_world.sdf'
    )

    robot_file = os.path.join(
        pkg, 'urdf', 'robot_model.xacro'
    )

    rviz_config = os.path.join(
        pkg, 'config', 'lab5.rviz'
    )

    robot_description = xacro.process_file(
        robot_file
    ).toxml()

    def launch_gazebo(context):
        gui = LaunchConfiguration('gui').perform(context)

        if gui.lower() == 'true':
            gz_args = '-r -v 3 ' + world
        else:
            gz_args = '-s -r -v 3 --headless-rendering ' + world

        return [
            IncludeLaunchDescription(
                PythonLaunchDescriptionSource(
                    os.path.join(
                        gz_pkg, 'launch', 'gz_sim.launch.py'
                    )
                ),
                launch_arguments={
                    'gz_args': gz_args
                }.items()
            )
        ]

    robot_state_publisher = Node(
        package='robot_state_publisher',
        executable='robot_state_publisher',
        parameters=[{
            'robot_description': robot_description,
            'use_sim_time': True
        }],
        output='screen'
    )

    spawn_robot = Node(
        package='ros_gz_sim',
        executable='create',
        arguments=[
            '-world', 'lab5_world',
            '-topic', '/robot_description',
            '-name', 'my_best_robot',
            '-x', '0',
            '-y', '0',
            '-z', '0.17'
        ],
        output='screen'
    )

    bridge = Node(
        package='ros_gz_bridge',
        executable='parameter_bridge',
        arguments=[
            '/scan@sensor_msgs/msg/LaserScan[gz.msgs.LaserScan',
            '/camera/image_raw@sensor_msgs/msg/Image[gz.msgs.Image',
            '/camera/camera_info@sensor_msgs/msg/CameraInfo[gz.msgs.CameraInfo',
            '/cmd_vel@geometry_msgs/msg/Twist]gz.msgs.Twist',
            '/odom@nav_msgs/msg/Odometry[gz.msgs.Odometry',
            '/clock@rosgraph_msgs/msg/Clock[gz.msgs.Clock',
            '/tf@tf2_msgs/msg/TFMessage[gz.msgs.Pose_V'
        ],
        output='screen'
    )

    joint_state_publisher = Node(
        package='joint_state_publisher',
        executable='joint_state_publisher',
        parameters=[{'use_sim_time': True}]
    )

    rviz = Node(
        package='rviz2',
        executable='rviz2',
        arguments=['-d', rviz_config],
        parameters=[{'use_sim_time': True}],
        condition=IfCondition(
            LaunchConfiguration('rviz')
        ),
        output='screen'
    )

    avoidance = Node(
        package='my_best_robot_simulation_setup',
        executable='obstacle_avoidance',
        condition=IfCondition(
            LaunchConfiguration('autonomous')
        ),
        output='screen'
    )

    def after_spawn(event, context):
        if event.returncode == 0:
            return [avoidance, rviz]
        return []

    return LaunchDescription([
        DeclareLaunchArgument(
            'autonomous', default_value='true'
        ),
        DeclareLaunchArgument(
            'gui', default_value='false'
        ),
        DeclareLaunchArgument(
            'rviz', default_value='false'
        ),
        RegisterEventHandler(
            OnProcessExit(
                target_action=spawn_robot,
                on_exit=after_spawn
            )
        ),
        OpaqueFunction(function=launch_gazebo),
        robot_state_publisher,
        joint_state_publisher,
        bridge,
        spawn_robot
    ])
