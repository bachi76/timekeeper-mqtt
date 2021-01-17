import logging
import importlib
import time

import paho.mqtt.client as client
import os

# https://github.com/willmcgugan/rich / https://github.com/willmcgugan/rich
from rich import print
from rich.console import Console
from rich.panel import Panel
from rich.prompt import IntPrompt, Prompt

import conf.config as cfg
from trainer.quiz_base import QuizBase
from trainer.stats import Stat

class Timekpr(object):
	def __init__(self):
		self.log = None
		self.time = 0
		self.spent = 0

def on_connect(mqttc, timekpr, flags, rc):
	logger.info("Connected to MQTT broker.")
	mqttc.subscribe(cfg.topic_left, 0)
	mqttc.subscribe(cfg.topic_spent, 0)
	mqttc.subscribe(cfg.topic_log, 0)


def on_message(mqttc, timekpr, msg):
	payload = msg.payload.decode('ascii')

	try:
		setattr(timekpr, msg.topic, payload)
	except Exception:
		logger.warning("Can't store msg {} with payload {}".format(msg.topic, payload))


def on_publish(mqttc, obj, mid):
	pass


def scnclr():
	""" Clear the screen """
	if os.name == 'nt':
		_ = os.system('cls')
	else:
		_ = os.system('clear')


if __name__ == '__main__':
	logger = logging.getLogger("Trainer")
	logger.info("Starting training session.")


	# Import training modules
	trainers = []
	for t in cfg.trainers:
		m = importlib.import_module("trainer.trainer_" + t)
		trainers.append(m.Trainer())

	# MQTT setup
	timekpr = Timekpr()
	mqttc = client.Client(userdata=timekpr)
	mqttc.on_message = on_message
	mqttc.on_connect = on_connect
	mqttc.on_publish = on_publish
	# mqttc.on_subscribe = on_subscribe
	# mqttc.on_log = on_log
	mqttc.connect(cfg.mqtt_server, cfg.mqtt_port, 60)
	# Subscribe in on_connect

	mqttc.loop_start()

	while True:

		txt_main = "Hallo [red bold]{}[/red bold], parat für ein Spiel?".format(cfg.user.title())
		txt_main += "\n\nFolgendes steht zur Auswahl:\n\n"

		i = 0
		for t in trainers:
			t: QuizBase
			i += 1
			txt_main +="[red bold]{}.[/red bold] [blue bold]{}[/blue bold] [grey italic]({})[/grey italic]\n".format(i, t.name, t.desc)

		scnclr()
		print(Panel(txt_main, title="Quiz Master 1.0 by Papa"))

		sel = 0
		while not 0 < sel <= i:
			sel = IntPrompt.ask("Was darfs sein? ")
		selected_trainer: QuizBase
		selected_trainer = trainers[sel - 1]

		logger.info("Starting {} trainer.".format(selected_trainer.name))
		console = Console()
		with console.status("Lade [blue bold]{}[/blue bold]...".format(selected_trainer.name)) as status:
			time.sleep(1.5)
			print("Fertig!")

		# Fixme: Produces sometimes hangs on trudi
		# with console.status("Erstelle schwierige Fragen...".format(selected_trainer.name)) as status:
		# 	time.sleep(1)
		# 	print("Parat!")

		#time.sleep(1)
		scnclr()

		# Load data, run, persist data
		selected_trainer.load()
		selected_trainer.run()
		selected_trainer.persist()

		result: Stat = selected_trainer.stats.last()
		addtime = round(result.points / cfg.points_per_minute)
		if result.points > 40:
			adj = "fette"
		elif result.points > 20:
			adj = "satte"
		elif result.points > 10:
			adj = "gemütliche"
		else:
			adj = "etwas magere"

		print(Panel("Das waren {} {} Punkte, {}!".format(adj, result.points, cfg.user.title())))
		logger.info("Completed {} with {} points in {}s".format(selected_trainer.name, result.points, result.time))

		with console.status("Gamezeit anpassen: +{} Minuten...".format(addtime)) as status:
			timekpr.log = ''
			mqttc.publish(cfg.topic_command, "points:{}".format(round(result.points)), qos=2)
			time.sleep(1)
			print("gemacht!")

		print()
		Prompt.ask("Drücke <Enter> für Weiter")
