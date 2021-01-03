#!/bin/bash

cd /home/bachi/timekpr-mqtt/
source venv/bin/activate
python3.6 -m manager.timekpr-mqtt-subscriber

# old way:
# /usr/bin/python3.6 /home/bachi/timekpr-mqtt/timekpr-mqtt-subscriber.py

