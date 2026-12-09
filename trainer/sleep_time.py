"""
Sleep-time quiz gating for the timekeeper trainer.

Public API:
    is_quiz_blocked(cfg, now=None, banked_minutes=0) -> bool
    get_sleep_time_for_today(cfg, now=None) -> time | None
"""

from datetime import datetime, time


def _parse_hhmm(s):
	"""Parse 'HH:MM' into a datetime.time object."""
	h, m = s.split(":")
	return time(int(h), int(m))


def get_sleep_time_for_today(cfg, now=None):
	"""
	Return the sleep time (datetime.time) for the current weekday,
	or None if the gate is disabled for today.

	Checks sleep_time_overrides first, then falls back to sleep_time.
	Returns None if sleep_time_enabled is False.
	"""
	if not getattr(cfg, "sleep_time_enabled", False):
		return None

	now = now or datetime.now()
	weekday = now.weekday()  # 0=Mon, 1=Tue, …, 6=Sun

	overrides = getattr(cfg, "sleep_time_overrides", {})
	if weekday in overrides:
		return overrides[weekday]  # may be None (disabled)

	return _parse_hhmm(cfg.sleep_time)


def is_quiz_blocked(cfg, now=None, banked_minutes=0):
	"""
	Return True if starting a new quiz should be blocked.

	Two-step logic:
	  1. If now is in the sleep period [sleep_time, morning_start) -> blocked.
	     This covers the evening after sleep and the overnight hours.
	  2. Else (active period), if now + banked_minutes >= sleep_time -> blocked.
	     The kid has so much banked time that a quiz would push past sleep.

	The sleep period wraps midnight when sleep_time > morning_start
	(e.g. sleep 22:15, morning 06:00 -> blocked from 22:15 to 06:00).
	"""
	sleep = get_sleep_time_for_today(cfg, now)
	if sleep is None:
		return False

	now = now or datetime.now()
	now_time = now.time()
	morning_start = _parse_hhmm(getattr(cfg, "sleep_time_morning_start", "06:00"))

	# Convert everything to minutes-of-day for simple arithmetic
	sleep_min = sleep.hour * 60 + sleep.minute
	morning_min = morning_start.hour * 60 + morning_start.minute
	now_min = now_time.hour * 60 + now_time.minute

	# Step 1: Check if we're in the sleep period [sleep_time, morning_start).
	# This wraps midnight when sleep_time > morning_start (the normal case).
	if sleep_min > morning_min:
		# Normal: e.g. sleep 22:15, morning 06:00
		in_sleep = now_min >= sleep_min or now_min < morning_min
	else:
		# Unusual: e.g. sleep 01:00, morning 06:00 (no midnight wrap)
		in_sleep = sleep_min <= now_min < morning_min

	if in_sleep:
		return True

	# Step 2: Active period. Check if banked time pushes past sleep_time.
	# We need the "next" sleep_time relative to now.
	if sleep_min < morning_min:
		# Unusual: sleep after midnight (e.g. sleep 01:00, morning 06:00).
		# Active period wraps midnight: [morning, 24:00) U [00:00, sleep).
		if now_min >= morning_min:
			sleep_target = sleep_min + 1440  # sleep is tomorrow
		else:
			sleep_target = sleep_min  # now is in [00:00, sleep), sleep is today
	else:
		# Normal: sleep before midnight (e.g. sleep 22:15, morning 06:00).
		sleep_target = sleep_min  # sleep is later today

	return now_min + int(banked_minutes) >= sleep_target
