import subprocess

"""
Just for testing 
"""
mqtt_server = "mqtt.eclipse.org"
mqtt_port = 1883

topic_command = "/bachitest/command"
topic_log = "/bachitest/log"
user = "oem"


def get_time_left():
	result: subprocess.CompletedProcess = subprocess.run(["timekpra", "--userinfo", user])
	print(result.stdout)

get_time_left()



