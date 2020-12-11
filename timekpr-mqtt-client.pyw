"""
Use this on a client machine that listens to the machine (linux or windows) that has
timekpr installed and running. That machine must be online and the user
logged in to allow the user to stay logged in on the client(s).

Note: For Windows, make this a .pyw file and run it with pythonw.exe to
be able to run it in the background.

"""

import subprocess
import time
import logging
import traceback
import sys
import atexit

import paho.mqtt.client as client
import paho.mqtt.publish as pub
import os
import logging

import config as cfg


dir_path = os.path.dirname(os.path.realpath(__file__))
logging.basicConfig(filename=dir_path + '/timekpr-mqtt.log', filemode="a", level=logging.INFO)


# Define initial values
status_online = True
status_time_left = 1

def logout(t=0):
    time.sleep(t)
    if os.name == "nt":
        os.system("shutdown -l -f")
    elif os.name == "posix":
        os.system('pkill -KILL -u {}'.format(cfg.user))
    else:
        logging.error("Error: OS type '{}' not implemented".format(os.name))

def on_connect(mqttc, obj, flags, rc):

    mqttc.subscribe(cfg.topic_left, 0)
    mqttc.subscribe(cfg.topic_log, 0)


def on_message(mqttc, obj, msg):
    global status_online, status_time_left

    payload = msg.payload.decode('ascii')

    if msg.topic == cfg.topic_log:
        status_online = True if payload == "Online" else False

    if msg.topic == cfg.topic_left:
        left_new = int(payload)
        if left_new != status_time_left :
            logging.info("Noch {} Minuten.".format(payload))
        status_time_left = left_new


def on_subscribe(mqttc, obj, mid, granted_qos):
    # print("Subscribed: " + str(mid) + " " + str(granted_qos))
    pass


def on_log(mqttc, obj, level, string):
    logging.debug(string)


atexit.register(logout)

mqttc = client.Client()
mqttc.on_message = on_message
mqttc.on_connect = on_connect
mqttc.on_subscribe = on_subscribe
mqttc.connect(cfg.mqtt_server, cfg.mqtt_port, 60)

mqttc.loop_start()

logging.info("Timekeeper ist aktiv :)")

try:
    retry_counter = 0
    while True:

        logging.debug("Time left: {}, Status: {}".format(status_time_left, status_online))

        if not status_online:
            if retry_counter < cfg.max_retries:
                retry_counter += 1
                logging.info("Master timekeeper is not online - retry {} / {}\n".format(retry_counter, cfg.max_retries))
            else:
                retry_counter = 0
                logging.info("Master timekeeper is not online - logging out in 30sec...\n")
                logout(30)

        if status_time_left < 1:
            logging.info("Master says time is over - logging out in 60 sec...\n")
            logout(60)

        time.sleep(5)


except Exception as e:
    logging.error(traceback.format_exc())
    mqttc.loop_stop()
    # logout(10)
