from launch import LaunchDescription
from launch.actions import DeclareLaunchArgument
from launch.substitutions import LaunchConfiguration
from launch_ros.actions import Node


def generate_launch_description():
    nao_ip_arg = DeclareLaunchArgument(
        'nao_ip',
        default_value='nao.local',
        description='Gercek NAO6 robotunun IP adresi veya hostname (nao.local)',
    )
    nao_port_arg = DeclareLaunchArgument(
        'nao_port',
        default_value='9559',
        description='NAOqi portu',
    )
    password_arg = DeclareLaunchArgument(
        'password',
        default_value='no_password',
        description='NAOqi baglanti sifresi (varsa)',
    )
    network_interface_arg = DeclareLaunchArgument(
        'network_interface',
        default_value='eth0',
        description='Konteyner ag arayuzu',
    )
    qi_listen_url_arg = DeclareLaunchArgument(
        'qi_listen_url',
        default_value='tcp://0.0.0.0:0',
        description='Gelen NAOqi baglantilari icin dinleme adresi',
    )

    naoqi_driver_node = Node(
        package='naoqi_driver',
        executable='naoqi_driver_node',
        output='screen',
        parameters=[{
            'nao_ip': LaunchConfiguration('nao_ip'),
            'nao_port': LaunchConfiguration('nao_port'),
            'password': LaunchConfiguration('password'),
            'network_interface': LaunchConfiguration('network_interface'),
            'qi_listen_url': LaunchConfiguration('qi_listen_url'),
        }],
        remappings=[
            ('/camera/front/image_raw', '/nao/camera/top/image_raw'),
            ('/camera/bottom/image_raw', '/nao/camera/bottom/image_raw'),
            ('/joint_angles', '/nao/joint_commands'),
            ('/speech', '/nao/say'),
            ('/head_touch', '/nao/tactile_touch'),
        ],
    )

    return LaunchDescription([
        nao_ip_arg,
        nao_port_arg,
        password_arg,
        network_interface_arg,
        qi_listen_url_arg,
        naoqi_driver_node,
    ])
