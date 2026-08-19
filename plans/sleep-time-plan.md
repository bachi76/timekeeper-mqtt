# Plan: Daily Sleep-Time Feature for timekeeper-mqtt

> Gate new quizzes when `now + banked_minutes >= sleep_time`.
> Banked time can still be spent past sleep (the kid plays until minutes run out).
> No client changes. Server untouched. Only the trainer is modified.

---

## 1. Goal

Prevent the kid from starting **new quizzes** too close to bedtime. Once sleep time
arrives, he can continue using whatever minutes he has already banked, but he
can't earn more. This keeps the feature simple — no client or server changes.

### Design decisions (confirmed with user)

| Decision | Choice |
|----------|--------|
| Scope | Trainer only (quiz gating). No server or client changes. |
| Banked time at sleep | Can be spent past sleep. the kid plays until minutes run out. |
| Overshoot | A quiz started before sleep time may run past sleep — that's OK. |
| Config location | `conf/config.py` (distributed via webserver `/config` as today) |
| KISS | One helper module, ~40 lines of logic. No new dependencies. |

---

## 2. Configuration Schema

Add to [`conf/config.py-dist`](conf/config.py-dist) (and the real `conf/config.py` on rex):

```python
# ── Sleep-time quiz gating ──────────────────────────────────────────
# When enabled, the trainer refuses to start a new quiz if
#   now + banked_minutes >= sleep_time
# (banked_minutes = timekpr.time, the minutes the kid has left).
# Banked time can still be spent past sleep — only new quizzes are blocked.

sleep_time_enabled = True

# Base sleep time as "HH:MM" (24h). Quizzes are blocked when this time is
# reached or passed, relative to the current clock time.
sleep_time = "22:15"

# Per-weekday overrides. Keys use Python datetime.weekday(): 0=Mon, 1=Tue, …, 6=Sun.
# Set to None to disable the sleep gate for that day (no limit).
sleep_time_overrides = {
    4: None,   # Friday    — no limit
    5: None,   # Saturday  — no limit
}

# Morning start: the earliest time quizzes are allowed again after sleep.
# Between sleep_time and morning_start the gate stays active.
# This prevents a "23:59 → 00:01" rollover loophole.
sleep_time_morning_start = "06:00"

# Message shown when the kid tries to start a quiz during sleep time.
# Shown in the trainer CLI (rich console, magenta bold).
sleep_time_message = "Es ist zu spät für neue Quizze — schlaf gut, the kid! 🌙"
```

### Why `None` for "no limit"

Using `None` is simpler than a sentinel string like `"off"`. The logic is:
`override is None` → gate disabled for this weekday. Clear and Pythonic.

---

## 3. New Module: [`trainer/sleep_time.py`](trainer/sleep_time.py)

A single pure-function module. No classes, no side effects, easily testable.

```python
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
      1. If now is in the sleep period [sleep_time, morning_start) → blocked.
         This covers the evening after sleep and the overnight hours.
      2. Else (active period), if now + banked_minutes >= sleep_time → blocked.
         the kid has so much banked time that a quiz would push past sleep.

    The sleep period wraps midnight when sleep_time > morning_start
    (e.g. sleep 22:15, morning 06:00 → blocked from 22:15 to 06:00).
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
        # Active period wraps midnight: [morning, 24:00) ∪ [00:00, sleep).
        if now_min >= morning_min:
            sleep_target = sleep_min + 1440  # sleep is tomorrow
        else:
            sleep_target = sleep_min  # now is in [00:00, sleep), sleep is today
    else:
        # Normal: sleep before midnight (e.g. sleep 22:15, morning 06:00).
        sleep_target = sleep_min  # sleep is later today

    return now_min + int(banked_minutes) >= sleep_target
```

### Key design points

1. **Pure functions** — no MQTT, no I/O. Easy to unit-test.
2. **`banked_minutes`** is `timekpr.time` (minutes left), passed in by the caller.
3. **Two-step logic** — first check if we're in the sleep period (always blocked),
   then check if banked time would push past sleep. Simpler than computing a
   threshold and reasoning about circular intervals.
4. **Sleep-period detection** handles midnight wrap: when `sleep_time > morning_start`
   (normal case, e.g. 22:15 / 06:00), the sleep period spans midnight. When
   `sleep_time <= morning_start` (unusual, e.g. 01:00 / 06:00), it doesn't wrap.
5. **Step 2 handles "next sleep" correctly** — when sleep is after midnight and
   we're in the evening, `sleep_target = sleep_min + 1440` (tomorrow). When we're
   in the early morning before sleep, `sleep_target = sleep_min` (today).
6. **No edge-case branching for large banked time** — the simple comparison
   `now + banked >= sleep_target` handles it naturally. If the kid has 975 min banked
   at 06:00, `360 + 975 = 1335 >= 1335` → blocked. Correct.
7. **`datetime.time` import** shadows the `time` module within this file, but
   this module never uses the `time` module, so no collision.

---

## 4. Integration Point: [`trainer/trainer.py`](trainer/trainer.py)

The existing daily-cap check (around line 144):

```python
# Stop if time used + left is nearing (10m earlier) the daily max.
if timekpr.spent + timekpr.time + 10 >= cfg.max_mins_day and not admin_mode:
    print("\n[green bold] Für heute ist es genug, Zeit für etwas anderes :-)[/green bold]\n")
    time.sleep(3)
    exit()
```

### Change

Add the sleep-time gate **immediately after** the existing `max_mins_day` check:

```python
# ── Sleep-time gate ──────────────────────────────────────────────
# Block new quizzes when now + banked_minutes >= sleep_time.
# Banked time can still be spent past sleep (no client/server changes).
if is_quiz_blocked(cfg, banked_minutes=timekpr.time) and not admin_mode:
    print(f"\n[magenta bold] {cfg.sleep_time_message}[/magenta bold]\n")
    time.sleep(3)
    exit()
```

> **Note**: The import `from trainer.sleep_time import is_quiz_blocked` goes at
> the **top of `trainer.py`** with the other imports, not inline.

### Why after the existing check

The `max_mins_day` check is the hard daily cap. The sleep-time gate is an
additional, independent gate. Keeping them separate (not merged) means:
- Each can be toggled independently.
- The existing check is untouched (no regression risk).
- Admin mode (`99`) bypasses both, as expected.

### Where exactly in the flow

```
trainer.py main()
  │
  ├─ Load balancer, import trainers
  ├─ Show menu
  ├─ the kid picks a quiz
  │
  ├─ [EXISTING] max_mins_day check  ← line ~144
  ├─ [NEW]      sleep-time check    ← inserted right after
  │
  ├─ load() → run() → persist()
  └─ publish points
```

The gate fires **after** the kid picks a quiz but **before** `load()`. This means
he sees the quiz menu, picks one, and then gets the sleep message if it's too
late. This is intentional — it's the simplest insertion point and matches the
existing pattern.

---

## 5. Day Rollover & Edge Cases

| Scenario | Behavior |
|----------|----------|
| **Normal evening** (20:00, 30 min banked, sleep 22:15) | Not in sleep period. `now + banked = 20:30 < 22:15` → allowed. |
| **Near threshold** (21:50, 30 min banked) | Not in sleep period. `now + banked = 22:20 >= 22:15` → blocked. |
| **Past sleep, before morning** (23:30) | In sleep period → blocked. the kid spends banked time. |
| **After morning** (06:30, 0 banked) | Not in sleep period. `now + banked = 06:30 < 22:15` → allowed. |
| **Friday/Saturday** | `override = None` → gate disabled entirely. No limit. |
| **Large banked time** (120 min, 20:00) | Not in sleep period. `now + banked = 22:00 < 22:15` → allowed. At 20:16 → `22:16 >= 22:15` → blocked. |
| **Huge banked time** (975 min, 06:00) | Not in sleep period. `now + banked = 360 + 975 = 1335 = 22:15` → blocked. the kid must spend bank first. |
| **Midnight rollover** (00:30, sleep was 22:15) | In sleep period (00:30 < 06:00) → blocked. Correct — it's still "night". |
| **Unusual: sleep after midnight** (23:00, sleep 01:00, 0 banked) | Not in sleep period. `now >= morning (06:00)` → `sleep_target = 60 + 1440 = 1500`. `1380 + 0 = 1380 < 1500` → allowed. Correct — 2h before sleep. |
| **Unusual: sleep after midnight, near** (00:30, sleep 01:00, 20 banked) | Not in sleep period (00:30 < 01:00). `now < morning` → `sleep_target = 60`. `30 + 20 = 50 < 60` → allowed. Correct — quiz + bank ends at 00:50, before 01:00 sleep. |
| **Unusual: sleep after midnight, at threshold** (00:45, sleep 01:00, 20 banked) | Not in sleep period. `sleep_target = 60`. `45 + 20 = 65 >= 60` → blocked. Correct — quiz + bank would push past 01:00. |
| **Admin mode** | Both checks bypassed. Admin can always start quizzes. |
| **Feature disabled** (`sleep_time_enabled = False`) | `get_sleep_time_for_today` returns `None` → `is_quiz_blocked` returns `False`. No-op. |
| **MQTT manual time add** (e.g. `settimeleft:+:1200` from phone) | Always works — the server is untouched. The sleep-time gate only blocks the trainer from starting quizzes. Manually adding time via MQTT dashboard is unaffected. |

### Why no server-side involvement

The server resets `time`/`spent` at day rollover (midnight). The sleep-time gate
is purely a trainer-side check based on wall-clock time and the current `timekpr.time`
value (which the trainer already receives via MQTT). No server changes needed.

MQTT commands (adding time, ticking, etc.) continue to work during sleep time —
the gate only prevents **new quizzes** from starting. the kid can still receive
manually-added time and spend his banked minutes past sleep.

---

## 6. Testing

### Unit tests: [`tests/test_sleep_time.py`](tests/test_sleep_time.py)

```python
from datetime import datetime
from types import SimpleNamespace
from trainer.sleep_time import is_quiz_blocked, get_sleep_time_for_today

def _cfg(**overrides):
    base = dict(
        sleep_time_enabled=True,
        sleep_time="22:15",
        sleep_time_overrides={4: None, 5: None},
        sleep_time_morning_start="06:00",
        sleep_time_message="Es ist zu spät für neue Quizze — schlaf gut, the kid! 🌙",
    )
    base.update(overrides)
    return SimpleNamespace(**base)

# Test cases:
# - disabled → never blocked
# - Friday/Saturday → never blocked
# - before threshold → allowed
# - at threshold → blocked
# - past sleep, before morning → blocked (in sleep period)
# - after morning → allowed
# - large banked time → blocked earlier
# - huge banked time → blocked (bank pushes past sleep)
# - midnight rollover → still blocked (in sleep period)
# - unusual: sleep after midnight, evening → allowed (sleep is tomorrow)
# - unusual: sleep after midnight, near sleep + banked → blocked
```

---

## 7. Deployment

```mermaid
flowchart LR
    A[Develop on gepard] --> B[git push to bitbucket]
    B --> C[SSH rex: git pull]
    C --> D[Update conf/config.py on rex]
    D --> E[Restart trainer — no server restart needed]
```

### Steps

1. **On gepard**: clone the repo (if not already), implement the changes.
2. `git push` to bitbucket.
3. **On rex**: `cd /home/bachi/timekeeper-mqtt && git pull`.
4. Update `conf/config.py` on rex with the new sleep-time settings.
5. Update `conf/config.py-dist` in the repo (for documentation/future deploys).
6. No server restart needed — the trainer reads config fresh each run.
   The next time the kid starts a quiz, the gate is active.

### Files changed

| File | Change |
|------|--------|
| [`trainer/sleep_time.py`](trainer/sleep_time.py) | **New** — pure-function sleep-time logic |
| [`trainer/trainer.py`](trainer/trainer.py) | **Modified** — add sleep-time gate after `max_mins_day` check (~5 lines) |
| [`conf/config.py-dist`](conf/config.py-dist) | **Modified** — add sleep-time config keys with comments |
| [`conf/config.py`](conf/config.py) (rex only) | **Modified** — add production sleep-time values |
| [`tests/test_sleep_time.py`](tests/test_sleep_time.py) | **New** — unit tests |

---

## 8. Summary

```mermaid
flowchart TD
    A[the kid starts trainer] --> B{max_mins_day check}
    B -->|over cap| C[Exit: genug für heute]
    B -->|under cap| D{sleep-time gate}
    D -->|blocked| E[Exit: zu spät, schlaf gut]
    D -->|allowed| F[Run quiz]
    F --> G[Award points via MQTT]
    G --> H[Server adds minutes to bank]
    H --> A
```

- **3 files new/modified in repo** + 1 config file on rex
- **~40 lines** of new logic (sleep_time.py)
- **~5 lines** added to trainer.py
- **No server changes, no client changes**
- **KISS**: one pure module, one integration point, one config block
