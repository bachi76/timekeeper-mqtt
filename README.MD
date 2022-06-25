# TIMEKEEPER-MQTT
A screen time manager for all your Linux and Windows devices and possibly other devices.
- Manage screen time from your mobile 
- Let your youngsters play quizzes to earn time
- Easily add your own code to monitor, add, remove time through the MQTT protocol

## Disclaimer
I've built this mainly for my own needs: Control the total time across multiple computers and both Linux and Windows,
ability to add apps that allow game time earning, freely configurable mobile app...

This all comes at the price of a not exactly a plug-and-play install, you'll need some determination :-).

## Setup

### MQTT broker
You need an accessible MQTT broker. I use and recommend Mosquitto:
http://www.steves-internet-guide.com/mosquitto-broker/

By default, the (non-ssl) port 1883 is used for communication and needs to be enabled.


### Application

Install Python on your system if needed. Windows note: Install python to c:\, not the user dir.

Clone this repo: 

`git clone git@bitbucket.org:bachi76/timekeeper-mqtt.git`

Create a virtual env (Linux):
```
python3 -m venv venv
source venv/bin/activate
```

Install the requirements:

```
pip3 install wheel
pip3 install -r requirements.txt
```
Windows note: Run this from an admin console / powershell, otherwise pip will install them in your personal folder
(bad when running as service).

In `./conf`, rename `config.py-dist` to `config.py` and adjust to your needs

Ensure the user has write permissions on the application folder (at least to ./logs, ./trainer/data and ./manager/data).


### Server

Poorman's service, example from a Raspberry Pi:

`crontab -e`

```
# Start the timekeeper server, with some delay to allow the mqtt broker to get active
@reboot sleep 30 && /home/pi/timekeeper-mqtt/venv/bin/python3 /home/pi/timekeeper-mqtt/timekpr-server-starter.py
```
Or configure it as a real system service.

If you get a numpy error (on RPi), do
```sudo apt-get install libatlas-base-dev```
(see https://github.com/numpy/numpy/issues/11110)


### Clients


#### Startup (Linux)
Add timekpr-mqtt-subscriber.py as a system service. Adjust `timekeeper-mqtt.service` to your needs, 
then copy to `/etc/systemd/system/timekeeper-mqtt.service`.

Then enable and start the service:
```
sudo systemctl enable timekeeper-mqtt
sudo systemctl start timekeeper-mqtt
```

#### Startup (Windows)
Create a "Scheduled Task" that will run the script on user logon. Use pythonw.exe to prevent a visible window.

1. Start the Scheduled Tasks program
2. Import the WinClientScheduledTaskExport.xml task.
3. Adjust paths and user names in the first three tabs to your setup
4. Click "Execute" - if it works, you should see a notification showing the remaining time.

Note: The trigger is the user's logon and it runs as this user. A tech-savy kid will be able to locate the client in the Task Manager and kill it.
I'll happily accept tested PRs that use a better method.

##### Run as Windows Service
Use the nssm (https://nssm.cc/). Start it with `nssm install`, then configure application=python.exe, working dir=timekeeper
folder, arguments=timekpr-client-starter.py. Create an empty log file in logs/ and send stdout and stderr to that file.


## Access via MQTT

Listen to Timekpr on the configured mqtt server and topic:
`mosquitto_sub -v -t "timekpr/#" -h <your-mqtt-server> -p 1883`

Send a time limit command:

`mosquitto_pub -h <your-mqtt-server> -t "timekpr/command" -m "settimeleft:=:2"`

Sets the time left value (in seconds) in timekpr for the configured user. Operators: + (add), - (subtract) or = (set). 

## Smartphone remote control
Use something like https://play.google.com/store/apps/details?id=com.app.vetru.mqttdashboard to build a neat control app.

You can import my Dashboard to the MQTT Dashboard app (via MQTT..) using the `mqtt-dashboard-import.json` file.

## Trainer / Quizmaster
To earn additional game time, run the trainer app.:

`python3 -m trainer.trainer`

This is where the dev-dad-fun really begins!

Configure the to be used trainers / quizzes here:

`trainers = ['english', 'deutsch', 'einmaleins_gemischt', 'einmaleins', 'geografie', 'english_neue', 'division']`

### Create your own trainers
You dev-dad most likely want to add your own quizzes, depending on your situation. You can use a Google Spreadsheet 
containing question/answers, then add a trainer_<quizzname>.py to ./trainer.

Example:

```
import time

import textdistance as textdistance
from rich.prompt import Prompt
from rich import print

from trainer.balance import Balance
from trainer.quiz_base import QuizBase
from trainer.stats import Stat
import pandas as pd

from trainer.trainer_gsheet_base import TrainerGsheetBase


class Trainer(TrainerGsheetBase):
	def __init__(self):
		super(Trainer, self).__init__("Geografie")

		self.name = "Geografie"
		self.desc = "Was ist wo auf unserer Erde?"

		# Google sheet: https://docs.google.com/spreadsheets/d/1yBvLqBpEKY-BeLPukEQVJjYsb9cDKuvCiI41zuKbd7s/edit#gid=1523306557
		self.questions_url = "https://docs.google.com/spreadsheets/d/e/2PACX-1vQPxx1BTgxXKdHqqrTRPXrkYbmmO3CAtpHa_TFBJf0ipJVuWadsx2oTZkRYFrP8klwZzny6wfEGktAr/pub?gid=1523306557&single=true&output=tsv"

		self.questions_per_set = 5
		self.points_per_full_answer = 18
		self.points_per_half_answer = 9
```

Adjust to your own Google Spreadsheet, and "publish" it as TSV, then add the url here.
Then, save to `./trainer/trainer_<yourquiz>` and adjust the configuration to include your quiz.
And that's it!

Of course you can invent your own. Inherit from QuizBase in that case. Have a look at `trainer_einmaleins.py` for an example.

Created good trainers? I'll happily add them via pull request.

### Balancing quizes and questions
Your kid needs to do all configured quizzes, they become disabled if done too often - the trainer keeps the balance.
Also, questions are balanced by correct answer and speed: Those answered incorrectly or slow pop up more often.
For details, check the code.


## More to do
There's definitively room for improvement. Multiple child accounts for example (I have no need for that).

Pull requests are most welcome.
