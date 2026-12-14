import os
from launch import LaunchDescription
from launch.actions import ExecuteProcess
from launch_ros.actions import Node
from ament_index_python.packages import get_package_share_directory, get_package_prefix

def generate_launch_description():
    pkg_dir = get_package_share_directory('nao6_xox')
    urdf_path = os.path.join(pkg_dir, 'resource', 'nao_webots.urdf')
    controllers_path = os.path.join(pkg_dir, 'resource', 'nao_controllers.yaml')

    webots_driver_share = get_package_share_directory('webots_ros2_driver')
    webots_driver_prefix = get_package_prefix('webots_ros2_driver')
    webots_controller_bin = os.path.join(webots_driver_share, 'scripts', 'webots-controller')

    nao_driver = ExecuteProcess(
        cmd=[
            webots_controller_bin,
            '--robot-name=NAO',
            '--protocol=tcp',
            '--ip-address=host.docker.internal',
            '--port=1234',
            'ros2',
            '--ros-args',
            '-p', f'robot_description:={urdf_path}',
            '--params-file', controllers_path,
        ],
        additional_env={'WEBOTS_HOME': webots_driver_prefix},
        output='screen',
    )

    joint_state_broadcaster_spawner = Node(
        package='controller_manager',
        executable='spawner',
        arguments=['joint_state_broadcaster'],
    )

    head_controller_spawner = Node(
        package='controller_manager',
        executable='spawner',
        arguments=['head_controller'],
    )

    return LaunchDescription([
        nao_driver,
        joint_state_broadcaster_spawner,
        head_controller_spawner,
    ])