from datetime import datetime
from types import SimpleNamespace

from trainer.sleep_time import is_quiz_blocked, get_sleep_time_for_today


def _cfg(**overrides):
	base = dict(
		sleep_time_enabled=True,
		sleep_time="22:15",
		sleep_time_overrides={4: None, 5: None},  # Fri/Sat: no limit
		sleep_time_morning_start="06:00",
		sleep_time_message="Es ist zu spät für neue Quizze — schlaf gut! 🌙",
	)
	base.update(overrides)
	return SimpleNamespace(**base)


def _dt(hh, mm, weekday=0):
	"""Create a datetime at HH:MM on the given weekday (0=Mon … 6=Sun)."""
	return datetime(2026, 1, 5 + weekday, hh, mm)  # Jan 5 2026 is a Monday


# ── Disabled / override tests ──────────────────────────────────────

def test_disabled_never_blocks():
	cfg = _cfg(sleep_time_enabled=False)
	assert not is_quiz_blocked(cfg, now=_dt(23, 30), banked_minutes=0)
	assert not is_quiz_blocked(cfg, now=_dt(23, 30), banked_minutes=999)


def test_friday_saturday_never_blocks():
	cfg = _cfg()
	# Friday (weekday=4) at 23:30
	assert not is_quiz_blocked(cfg, now=_dt(23, 30, weekday=4), banked_minutes=0)
	# Saturday (weekday=5) at 23:30
	assert not is_quiz_blocked(cfg, now=_dt(23, 30, weekday=5), banked_minutes=0)


def test_get_sleep_time_disabled():
	cfg = _cfg(sleep_time_enabled=False)
	assert get_sleep_time_for_today(cfg, now=_dt(12, 0)) is None


def test_get_sleep_time_friday():
	cfg = _cfg()
	assert get_sleep_time_for_today(cfg, now=_dt(12, 0, weekday=4)) is None


def test_get_sleep_time_monday():
	cfg = _cfg()
	result = get_sleep_time_for_today(cfg, now=_dt(12, 0, weekday=0))
	assert result is not None
	assert result.hour == 22
	assert result.minute == 15


# ── Normal case: sleep 22:15, morning 06:00 ────────────────────────

def test_normal_evening_allowed():
	# 20:00, 30 min banked -> 20:30 < 22:15 -> allowed
	assert not is_quiz_blocked(_cfg(), now=_dt(20, 0), banked_minutes=30)


def test_near_threshold_blocked():
	# 21:50, 30 min banked -> 22:20 >= 22:15 -> blocked
	assert is_quiz_blocked(_cfg(), now=_dt(21, 50), banked_minutes=30)


def test_in_sleep_period_blocked():
	# 23:30 -> in sleep period -> blocked
	assert is_quiz_blocked(_cfg(), now=_dt(23, 30), banked_minutes=0)


def test_after_morning_allowed():
	# 06:30, 0 banked -> not in sleep, 06:30 < 22:15 -> allowed
	assert not is_quiz_blocked(_cfg(), now=_dt(6, 30), banked_minutes=0)


def test_midnight_rollover_blocked():
	# 00:30 -> in sleep period (before morning) -> blocked
	assert is_quiz_blocked(_cfg(), now=_dt(0, 30), banked_minutes=0)


def test_large_banked_time_allowed_early():
	# 20:00, 120 min banked -> 22:00 < 22:15 -> allowed
	assert not is_quiz_blocked(_cfg(), now=_dt(20, 0), banked_minutes=120)


def test_large_banked_time_blocked_later():
	# 20:16, 120 min banked -> 22:16 >= 22:15 -> blocked
	assert is_quiz_blocked(_cfg(), now=_dt(20, 16), banked_minutes=120)


def test_huge_banked_time_blocked():
	# 06:00, 975 min banked -> 360 + 975 = 1335 = 22:15 -> blocked
	assert is_quiz_blocked(_cfg(), now=_dt(6, 0), banked_minutes=975)


def test_huge_banked_time_just_under():
	# 06:00, 974 min banked -> 360 + 974 = 1334 < 1335 -> allowed
	assert not is_quiz_blocked(_cfg(), now=_dt(6, 0), banked_minutes=974)


# ── Unusual case: sleep after midnight (sleep 01:00, morning 06:00) ─

def _cfg_unusual(**overrides):
	base = dict(
		sleep_time_enabled=True,
		sleep_time="01:00",
		sleep_time_overrides={},
		sleep_time_morning_start="06:00",
		sleep_time_message="sleep",
	)
	base.update(overrides)
	return SimpleNamespace(**base)


def test_unusual_evening_allowed():
	# 23:00, 0 banked, sleep 01:00 -> sleep_target=1500, 1380 < 1500 -> allowed
	assert not is_quiz_blocked(_cfg_unusual(), now=_dt(23, 0), banked_minutes=0)


def test_unusual_near_sleep_allowed():
	# 00:30, 20 banked, sleep 01:00 -> sleep_target=60, 30+20=50 < 60 -> allowed
	assert not is_quiz_blocked(_cfg_unusual(), now=_dt(0, 30), banked_minutes=20)


def test_unusual_at_threshold_blocked():
	# 00:45, 20 banked, sleep 01:00 -> sleep_target=60, 45+20=65 >= 60 -> blocked
	assert is_quiz_blocked(_cfg_unusual(), now=_dt(0, 45), banked_minutes=20)


def test_unusual_in_sleep_period_blocked():
	# 01:30 -> in sleep period [01:00, 06:00) -> blocked
	assert is_quiz_blocked(_cfg_unusual(), now=_dt(1, 30), banked_minutes=0)


def test_unusual_after_morning_allowed():
	# 06:30, 0 banked -> not in sleep, sleep_target=1500, 390 < 1500 -> allowed
	assert not is_quiz_blocked(_cfg_unusual(), now=_dt(6, 30), banked_minutes=0)


# ── Missing config keys (graceful degradation) ──────────────────────

def test_missing_sleep_time_keys():
	"""If sleep_time_enabled is missing, gate should be disabled (no crash)."""
	cfg = SimpleNamespace()
	assert not is_quiz_blocked(cfg, now=_dt(12, 0), banked_minutes=0)
