#!/bin/bash
sudo docker run -it --rm -e DISPLAY=:0 -v /tmp/.X11-unix:/tmp/.X11-unix --ipc=host --runtime=nvidia --net=host --device=/dev/video0 --env-file /home/adam/Bed-exit-detection/.env -v /run/dbus/system_bus_socket:/run/dbus/system_bus_socket -v /home/adam/Bed-exit-detection:/app -w /app ultralytics/ultralytics:latest-jetson-jetpack6
