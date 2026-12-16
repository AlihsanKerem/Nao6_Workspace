FROM ros:humble-ros-base  
  
ENV DEBIAN_FRONTEND=noninteractive  
  
RUN apt-get update && apt-get install -y --no-install-recommends \
    python3-colcon-common-extensions \
    python3-pip \
    git \
    curl \
    iputils-ping \
    netcat-openbsd \
    ros-humble-webots-ros2 \
    ros-humble-naoqi-driver \
    ros-humble-rqt-image-view \
    ros-humble-rviz2 \
    && rm -rf /var/lib/apt/lists/*  

WORKDIR /ros2_ws  

RUN echo "source /opt/ros/humble/setup.bash" >> /root/.bashrc  

CMD ["bash"]

