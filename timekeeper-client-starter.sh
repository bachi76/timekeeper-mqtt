#!/bin/bash

cd /home/bachi/timekeeper-mqtt/
git pull
source venv/bin/activate
pip3 install --upgrade -r requirements.txt
python3 timekpr-client-starter.py



