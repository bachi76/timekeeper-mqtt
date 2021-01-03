import os
import subprocess
import time
import logging
import traceback
import sys

import paho.mqtt.client as client

# Run from project root folder with ' python3 -m manager.timekpr-mqtt-subscriber'

import conf.config as cfg

logger = logging.getLogger("Manager")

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

def set_time_left(mode, time):
    time = str(int(time))
    result: subprocess.CompletedProcess = subprocess.run(["timekpra", "--settimeleft", cfg.user, mode, time])
    if result.returncode == 0:  # timekpra doesn't return non-0 when an error happens :-/
        logger.info("Set time left: {}{}".format(mode, time))
        mqttc.publish(cfg.topic_log, "Success!")
        publish_stats()
        return True

    else:
        logger.error("Returncode was non-zero")
        mqttc.publish(cfg.topic_log, "Error!")
        return False


def on_connect(mqttc, obj, flags, rc):
    logger.info("Connected to MQTT broker.")
    mqttc.subscribe(cfg.topic_command, 2)


def on_message(mqttc, obj, msg):
    try:
        payload = msg.payload.decode('ascii')
        logger.debug("Received: " + msg.topic + ": " + payload)

        cmd = payload.split(":")

        # Example msg: "settimeleft:+:20". Modes: "+", "-", "="
        print(cmd[0])
        if str(cmd[0]) == 'settimeleft':
            mode = cmd[1]
            time = cmd[2]
            set_time_left(mode, time)

        # Example msg: "points:535"
        if str(cmd[0]) == 'points':
            points = int(cmd[1])
            time = points / cfg.points_per_minute * 60
            if set_time_left("+", time):
                logger.info("Added {}s for {} points.".format(time, points))

    except Exception as e:
        logger.error(e, exc_info=True)


def on_publish(mqttc, obj, mid):
    pass


def on_subscribe(mqttc, obj, mid, granted_qos):
    #print("Subscribed: " + str(mid) + " " + str(granted_qos))
    pass

def on_log(mqttc, obj, level, string):
    logger.debug(string)

logger.info("Starting timekpr-mqtt...")

mqttc = client.Client()
mqttc.on_message = on_message
mqttc.on_connect = on_connect
mqttc.on_publish = on_publish
mqttc.on_subscribe = on_subscribe
# Uncomment to enable debug messages (including exceptions from handlers!)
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
    logger.error(traceback.format_exc())
    mqttc.loop_stop()
