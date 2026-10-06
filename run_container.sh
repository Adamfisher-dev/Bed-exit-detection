#!/bin/bash
sudo docker run -it --rm --ipc=host --runtime=nvidia --device=/dev/video0 -v /home/adam/Bed-exit-detection:/app -w /app ultralytics/ultralytics:latest-jetson-jetpack6
