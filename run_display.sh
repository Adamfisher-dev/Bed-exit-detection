#!/bin/bash
sudo docker run -it --rm --ipc=host --runtime=nvidia --device=/dev/video0 -e DISPLAY=$DISPLAY -v /tmp/.X11-unix:/tmp/.X11-unix -v /home/adam/Bed-exit-detection:/app -w /app ultralytics/ultralytics:latest-jetson-jetpack6
