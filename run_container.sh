#!/bin/bash
sudo docker run -it --rm --ipc=host --runtime=nvidia --net=host --device=/dev/video0 -v /run/dbus/system_bus_socket:/run/dbus/system_bus_socket -v /home/adam/Bed-exit-detection:/app -w /app ultralytics/ultralytics:latest-jetson-jetpack6
