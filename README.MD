# TIMEKPR-MQTT
An MQTT-based remote control for Timekeepr-nEXT
(https://mjasnik.gitlab.io/timekpr-next/)

## Disclaimer
I've built this mainly for my own needs: Control the total time across multiple computers and both Linux and Windows. 
This is not exactly a plug-and-play install, you'll need some determination :-).

## Setup
Install _timekpr-next_ (on the main linux computer only)

`sudo add-apt-repository ppa:mjasnik/ppa
sudo apt update
sudo apt install timekpr-next`

Clone this repo. Make sure you have Python 3.6+ and the Paho MQTT libraries (https://pypi.org/project/paho-mqtt/) installed.

Rename config.py-dist to config.py and adjust to your needs

Add timekpr-mqtt-subscriber.py as a system service. Adjust `timekpr-mqtt.service` to your needs, 
then copy to `/etc/systemd/system/timekpr-mqtt.service`.

Then enable and start the service:
`systemctl enable timekpr-mqtt
systemctl start timekpr-mqtt`

## Access via MQTT

Listen to Timekpr on the configured mqtt server and topic:
`mosquitto_sub -v -t "timekpr/#" -h <your-mqtt-server> -p 1883`

Send a time limit command:

`mosquitto_pub -h <your-mqtt-server> -t "timekpr/command" -m "settimeleft:=:2"`

Sets the time left value (in seconds) in timekpr for the configured user. Operators: + (add), - (subtract) or = (set). 

## Smartphone remote control
Use something like https://play.google.com/store/apps/details?id=com.app.vetru.mqttdashboard to build a neat control app.

You can import my Dashboard to the MQTT Dashboard app (via MQTT..) using the `mqtt-dashboard-import.json` file.

## Add more computers
You can add more computers to the time tracking, however the main computer that runs the timekpr instance needs to be 
online and the user logged in. Client computers then fetch the remaining time from the master timekpr. If the user 
logs out of the master computer, the client computers will log out the user, too.

Install `timekpr-mqtt-client.pyw` as user-started program. For windows use `pythonw.exe` and `.pyw` extension to prevent a
window opening. On Linux, rename it to `.py` and start as usual.

You might want to display the log in `timekpr-mqtt.log` to show status updates to the user.

## Timekpr priorities
Timekpr's daily time restrictions have priority over the time left: If the user cannot log in
while Timekpr shows time left, it's likely due to access time restrictions in timekpr.

## More to do
There's much to be improved. Multiple child accounts for example (I have no need for that). Or commands than just settime.
Or build your own math training prog. that will let your child earn bonus time. 

Pull requests are most welcome.
