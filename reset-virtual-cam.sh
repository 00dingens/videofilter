#!/bin/bash

# Reset devices to default
sudo modprobe -r v4l2loopback

# Create virtual cam
sudo modprobe v4l2loopback devices=1 video_nr=10 card_label="RafaelCam" exclusive_caps=1

# List video devices
v4l2-ctl --list-devices
