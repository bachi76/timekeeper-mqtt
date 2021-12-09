"""
This is the new server that will manage time and commands. It does no longer require and remote-control
the timekpr linux application.
"""
import datetime
import json
import os
import subprocess
import logging
import time
import traceback
import sys
import pandas as pd
import paho.mqtt.client as client

# Run from project root folder with ' python3 -m manager.timekpr-mqtt-subscriber'

import conf.config as cfg
from trainer import history


class Timekpr(object):
	def __init__(self):
		self.log = None
		self.time = cfg.free_mins_per_day
		self.spent = 0
		self.points = 0
		self.date: datetime.datetime = datetime.datetime.today()

		# Multiple devices in parallel are allowed and counted as one.
		# If one client sets this to True during a given minute, the end-of-minute bookkeeping
		# will substract that minute and set to False again.
		self.tick = False

		self.update()


	# Must be called every minute
	def update(self):

		# If at least one client device was active this minute, count it as used
		if self.tick and self.time > 0:
			self.time -= 1
			self.spent += 1
			self.tick = False
			#logger.debug("Current minute counts as used.")

			if self.time == 0: # send only once
				logger.info(f'Time used up! ({self.spent}m used)')

		# Reset stats at the beginning of a new day
		if self.date.day != datetime.datetime.today().day:
			logger.info(f'Today totals: spent: {self.spent}m, points: {self.points}, left: {self.time}m')

			# Update / reset stats for a new day
			self.date = datetime.datetime.today()
			self.time = cfg.free_mins_per_day
			self.spent = 0
			self.points = 0


def publish_stats():
	mqttc.publish(cfg.topic_log, "Online", retain=True)
	mqttc.publish(cfg.topic_left, timekpr.time, retain=True)
	mqttc.publish(cfg.topic_spent, timekpr.spent, retain=True)


def set_time_left(mode, time_requested):

	# Remotes use seconds for commands for historical reasons
	time_requested = int(int(time_requested) / 60)

	# Calc the max allowed time to set or add (in s)
	time_max = (cfg.max_mins_day - timekpr.spent)
	if mode == "+":
		time_max -= timekpr.time

	logger.debug("Requested: {}, Max left: {}".format(time_requested, time_max))

	# Cut request to max bounds
	time = min(time_requested, time_max)
	if mode == "=":
		timekpr.time = time
	elif mode == "+":
		timekpr.time += time
	elif mode == "-":
		timekpr.time -= time
		if timekpr.time < 0: timekpr.time = 0

	logger.info("Set time left: {}{}".format(mode, time))

	if time_requested == time:
		mqttc.publish(cfg.topic_log, "Success!")
	else:
		mqttc.publish(cfg.topic_log, "OVER!")

	publish_stats()
	return True


def on_connect(mqttc, obj, flags, rc):
	logger.info("Connected to MQTT broker.")
	mqttc.subscribe(cfg.topic_command, 2)
	mqttc.subscribe(cfg.topic_results, 2)


def on_message(mqttc, obj, msg):
	if msg.topic == cfg.topic_command:
		on_command(msg)

	if msg.topic == cfg.topic_results:
		on_result(msg)


def on_result(msg):
	payload = msg.payload.decode('ascii')
	logger.debug("Received: " + msg.topic + ": " + payload)

	try:
		data = json.loads(payload)
		history.add(data)
	except:
		logger.error(f"Error decoding result json payload: {payload}")


def on_command(msg):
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

		# Example msg: "tick"
		if str(cmd[0]) == 'tick':
			logger.info("Tick received")
			timekpr.tick = True


	except Exception as e:
		logger.error(e, exc_info=True)


def on_publish(mqttc, obj, mid):
	pass


def on_subscribe(mqttc, obj, mid, granted_qos):
	#print("Subscribed: " + str(mid) + " " + str(granted_qos))
	pass

def on_log(mqttc, obj, level, string):
	logger.debug(string)


timekpr = Timekpr()
logger = logging.getLogger("Server")

logger.info("Starting timekpr-mqtt...")


mqttc = client.Client()
mqttc.on_message = on_message
mqttc.on_connect = on_connect
mqttc.on_publish = on_publish
mqttc.on_subscribe = on_subscribe
# Uncomment to enable debug messages (including exceptions from handlers!)
# mqttc.on_log = on_log
mqttc.will_set(cfg.topic_log, 'Offline', 0, retain=True)
mqttc.connect(cfg.mqtt_server, cfg.mqtt_port, 75)
# Subscribe in on_connect

mqttc.loop_start()

try:
	while True:
		timekpr.update()
		publish_stats()
		time.sleep(60)

except Exception as e:
	logger.error(traceback.format_exc())
	mqttc.loop_stop()
