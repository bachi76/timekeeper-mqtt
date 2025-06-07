""" Acts as an interface to OS-specific functions """

import logging
import os
from plyer import notification


def logout(timer: int = 0) -> None:
	"""Logs out the current user.

	Args:
		timer (int, optional): The time in seconds before logging out. Defaults to 0.

	Raises:
		NotImplementedError: This function is not implemented for the current OS.
	"""
	raise NotImplementedError("Not implemented")


def user_is_active(username: str) -> bool:
	"""Checks if a user is active.

	Args:
		username (str): The name of the user to check.

	Raises:
		NotImplementedError: This function is not implemented for the current OS.

	Returns:
		bool: True if the user is active, False otherwise.
	"""
	raise NotImplementedError("Not implemented")


def notify(title: str = "", text: str = "", timeout: int = 10) -> None:
	"""Sends a desktop notification.

	This function will send a notification to the user's desktop. If it fails
	(e.g. on Windows with 'Shell_NotifyIconW failed'), it will log a debug
	message.

	Args:
		title (str, optional): The title of the notification. Defaults to "".
		text (str, optional): The body of the notification. Defaults to "".
		timeout (int, optional): The time in seconds the notification is visible. Defaults to 10.
	"""
	try:
		notification.notify(title=title, message=text, timeout=timeout)
		logging.info(f'Notify: "{title}" "{text}"')
	except Exception as e:
		logging.debug(f"Failed to send notification: {e}")



# Map OS-specific functions to their implementation

if os.name == "nt":
	from device import device_nt
	logout = device_nt.logout
	user_is_active = device_nt.user_is_active

elif os.name == "posix":
	from device import device_posix

	logout = device_posix.logout
	user_is_active = device_posix.user_is_active

else:
	logging.error("Error: OS type '{}' not implemented".format(os.name))
