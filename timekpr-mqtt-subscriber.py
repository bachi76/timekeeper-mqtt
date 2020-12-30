import os
import subprocess
import time
import logging
import traceback
import sys

import paho.mqtt.client as client

import config as cfg

dir_path = os.path.dirname(os.path.realpath(__file__))
logging.basicConfig(filename=dir_path + '/timekpr-mqtt.log', filemode="a", level=logging.INFO)


def publish_stats():
    mqttc.publish(cfg.topic_log, "Online", retain=True)

    info = userinfo(cfg.user)
    mqttc.publish(cfg.topic_left, int(int(info['TIME_LEFT_DAY']) / 60), retain=True)
    mqttc.publish(cfg.topic_spent, int(int(info['TIME_SPENT_DAY']) / 60), retain=True)


def userinfo(user):
    result: subprocess.CompletedProcess = subprocess.check_output(["timekpra", "--userinfo", user])
    out = result.decode(sys.stdout.encoding).splitlines()

    userinfo = {}
    for line in out:
        if ": " in line:
            k, v = line.split(": ")
            userinfo[k] = v

    # Some fields are not always set
    if 'TIME_LEFT_DAY' not in userinfo:
        userinfo['TIME_LEFT_DAY'] = '0'

    if 'TIME_SPENT_DAY' not in userinfo:
        userinfo['TIME_SPENT_DAY'] = '0'

    return userinfo


def on_connect(mqttc, obj, flags, rc):
    logging.info("Connected to MQTT broker.")
    mqttc.subscribe(cfg.topic_command, 0)


def on_message(mqttc, obj, msg):
    payload = msg.payload.decode('ascii')
    print(msg.topic + " " + str(msg.qos) + " " + payload)

    cmd = payload.split(":")

    # Example msg: "settimeleft:+:20". Modes: "+", "-", "="
    print(cmd[0])
    if str(cmd[0]) == 'settimeleft':
        mode = cmd[1]
        time = cmd[2]
        result: subprocess.CompletedProcess = subprocess.run(["timekpra", "--settimeleft", cfg.user, mode, time])
        if result.returncode == 0:  # timekpra doesn't return non-0 when an error happens :-/
            logging.info("Set time left: {}{}".format(mode, time))
            mqttc.publish(cfg.topic_log, "Success!")
            publish_stats()

        else:
            logging.error("Returncode from payload '{}' was non-zero".format(payload))
            mqttc.publish(cfg.topic_log, "Error!")


def on_publish(mqttc, obj, mid):
    pass


def on_subscribe(mqttc, obj, mid, granted_qos):
    #print("Subscribed: " + str(mid) + " " + str(granted_qos))
    pass

def on_log(mqttc, obj, level, string):
    logging.debug(string)

logging.info("Starting timekpr-mqtt...")

mqttc = client.Client()
mqttc.on_message = on_message
mqttc.on_connect = on_connect
mqttc.on_publish = on_publish
mqttc.on_subscribe = on_subscribe
# Uncomment to enable debug messages
# mqttc.on_log = on_log
mqttc.will_set(cfg.topic_log, 'Offline', 0, retain=True)
mqttc.connect(cfg.mqtt_server, cfg.mqtt_port, 60)
# Subscribe in on_connect

mqttc.loop_start()

try:
    while True:
        publish_stats()
        time.sleep(60)


except Exception as e:
    logging.error(traceback.format_exc())
    mqttc.loop_stop()
