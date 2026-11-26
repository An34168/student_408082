import os
import tempfile
import xacro

from ament_index_python.packages import get_package_share_directory
from launch import LaunchDescription
from launch.actions import (
    IncludeLaunchDescription,
    RegisterEventHandler
)
from launch.event_handlers import OnProcessExit
from launch.launch_description_sources import PythonLaunchDescriptionSource
from launch_ros.actions import Node


def generate_launch_description():

    package_name = 'my_best_robot_simulation_control'
    package_dir = get_package_share_directory(package_name)

    robot_file = os.path.join(
        package_dir, 'urdf', 'robot_model.xacro'
    )

    controllers_file = os.path.join(
        package_dir, 'config', 'controllers.yaml'
    )

    robot_description = xacro.process_file(robot_file).toxml()

    with tempfile.NamedTemporaryFile(
        mode='w', suffix='.urdf', delete=False
    ) as file:
        file.write(robot_description)
        urdf_file = file.name

    gazebo = IncludeLaunchDescription(
        PythonLaunchDescriptionSource(
            os.path.join(
                get_package_share_directory('ros_gz_sim'),
                'launch',
                'gz_sim.launch.py'
            )
        ),
        launch_arguments={
            'gz_args': '-s -r empty.sdf'
        }.items()
    )

    robot_state_publisher = Node(
        package='robot_state_publisher',
        executable='robot_state_publisher',
        parameters=[{
            'robot_description': robot_description,
            'use_sim_time': True
        }],
        output='screen'
    )

    clock_bridge = Node(
        package='ros_gz_bridge',
        executable='parameter_bridge',
        arguments=[
            '/clock@rosgraph_msgs/msg/Clock[gz.msgs.Clock'
        ],
        output='screen'
    )

    spawn_robot = Node(
        package='ros_gz_sim',
        executable='create',
        arguments=[
            '-world', 'empty',
            '-file', urdf_file,
            '-name', 'my_best_robot',
            '-z', '0.2'
        ],
        output='screen'
    )

    joint_state_broadcaster = Node(
        package='controller_manager',
        executable='spawner',
        arguments=[
            'joint_state_broadcaster',
            '--controller-manager', '/controller_manager',
            '--controller-manager-timeout', '60'
        ],
        output='screen'
    )

    velocity_controller = Node(
        package='controller_manager',
        executable='spawner',
        arguments=[
            'velocity_controller',
            '--controller-manager', '/controller_manager',
            '--controller-manager-timeout', '60',
            '--param-file', controllers_file
        ],
        output='screen'
    )

    diff_drive = Node(
        package=package_name,
        executable='diff_drive',
        name='diff_drive',
        output='screen'
    )

    return LaunchDescription([
        RegisterEventHandler(
            OnProcessExit(
                target_action=spawn_robot,
                on_exit=[
                    joint_state_broadcaster,
                    velocity_controller
                ]
            )
        ),
        gazebo,
        robot_state_publisher,
        clock_bridge,
        spawn_robot,
        diff_drive
    ])
