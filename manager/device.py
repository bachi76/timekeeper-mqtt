""" Acts as an interface to OS-specific functions """

import logging
import os
from plyer.utils import platform
from plyer import notification


def logout(timer=0):
	raise "Not implemented"


def user_is_active(username: str) -> bool:
	raise "Not implemented"


def notify(title: str = '', text: str = '', timeout: int = 10):
	notification.notify(title=title, message=text, timeout=timeout)
	logging.info(f'Notify: "{title}" "{text}"')


if os.name == "nt":
	from . import device_nt
	logout = device_nt.logout

elif os.name == "posix":
	from . import device_posix
	logout = device_posix.logout

else:
	logging.error("Error: OS type '{}' not implemented".format(os.name))
