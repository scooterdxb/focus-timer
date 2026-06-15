#!/usr/bin/env python3
"""Focus Timer — a terminal Pomodoro timer with ASCII progress bar and session tracking."""

import time
import sys
import os
import json
import signal
from datetime import datetime, date

SESSIONS_FILE = os.path.join(os.path.dirname(__file__), "sessions.json")

WORK_MINS   = 25
SHORT_BREAK = 5
LONG_BREAK  = 15
LONG_EVERY  = 4

WIDTH = 40

COLORS = {
    "red":    "\033[91m",
    "green":  "\033[92m",
    "yellow": "\033[93m",
    "cyan":   "\033[96m",
    "bold":   "\033[1m",
    "reset":  "\033[0m",
}

def c(color, text):
    return f"{COLORS[color]}{text}{COLORS['reset']}"

def beep(n=1):
    for _ in range(n):
        sys.stdout.write("\a")
        sys.stdout.flush()
        time.sleep(0.3)

def load_sessions():
    if os.path.exists(SESSIONS_FILE):
        with open(SESSIONS_FILE) as f:
            return json.load(f)
    return {"total": 0, "by_date": {}}

def save_session(data):
    data["total"] += 1
    today = str(date.today())
    data["by_date"][today] = data["by_date"].get(today, 0) + 1
    with open(SESSIONS_FILE, "w") as f:
        json.dump(data, f)

def draw_bar(elapsed, total, color="cyan"):
    pct = elapsed / total
    filled = int(pct * WIDTH)
    bar = "█" * filled + "░" * (WIDTH - filled)
    pct_str = f"{int(pct * 100):3d}%"
    return c(color, f"[{bar}] {pct_str}")

def draw_header(label, session_count):
    print(c("bold", f"\n  🍅 Focus Timer  ·  Session #{session_count + 1}"))
    print(c("yellow", f"  ─── {label} ───"))

def countdown(label, minutes, color, session_data, count):
    total = minutes * 60
    draw_header(label, count)
    interrupted = False

    def handle_int(sig, frame):
        nonlocal interrupted
        interrupted = True

    old = signal.signal(signal.SIGINT, handle_int)

    try:
        for elapsed in range(total + 1):
            remaining = total - elapsed
            mins, secs = divmod(remaining, 60)
            time_str = f"{mins:02d}:{secs:02d}"

            line = f"\r  {draw_bar(elapsed, total, color)}  {c('bold', time_str)} "
            sys.stdout.write(line)
            sys.stdout.flush()

            if elapsed == total:
                break
            if interrupted:
                break
            time.sleep(1)
    finally:
        signal.signal(signal.SIGINT, old)

    print()

    if interrupted:
        print(c("red", "\n  ⚠ Interrupted."))
        return False

    beep(2)
    return True

def show_stats(data):
    today = str(date.today())
    today_count = data["by_date"].get(today, 0)
    total = data["total"]
    print(c("bold", "\n  📊 Stats"))
    print(f"     Today  : {c('green', str(today_count))} session{'s' if today_count != 1 else ''}")
    print(f"     All time: {c('cyan', str(total))} sessions  ({total * WORK_MINS} min focused)")
    if data["by_date"]:
        best_day, best = max(data["by_date"].items(), key=lambda x: x[1])
        print(f"     Best day: {c('yellow', best_day)} — {best} sessions")

def run():
    os.system("clear")
    print(c("bold", c("cyan", "\n  🍅 Focus Timer — Pomodoro\n")))
    print(f"  Work {WORK_MINS}m  ·  Short break {SHORT_BREAK}m  ·  Long break {LONG_BREAK}m (every {LONG_EVERY})\n")
    print("  Press  Ctrl+C  to skip/exit.\n")
    time.sleep(1)

    data = load_sessions()
    completed = 0

    while True:
        # Work session
        ok = countdown("FOCUS", WORK_MINS, "cyan", data, completed)
        if not ok:
            break

        completed += 1
        save_session(data)
        show_stats(data)

        # Break
        if completed % LONG_EVERY == 0:
            label, mins = "LONG BREAK", LONG_BREAK
            clr = "green"
        else:
            label, mins = "SHORT BREAK", SHORT_BREAK
            clr = "yellow"

        print(c("bold", f"\n  ☕  Take a {label.lower()} ({mins}m)\n"))
        beep(1)
        ok = countdown(label, mins, clr, data, completed)
        if not ok:
            break

        print(c("bold", "\n  Ready for the next session? Press Enter…"))
        try:
            input()
        except (EOFError, KeyboardInterrupt):
            break

    show_stats(data)
    print(c("green", "\n  Great work! See you next time.\n"))

if __name__ == "__main__":
    if len(sys.argv) > 1 and sys.argv[1] in ("--stats", "-s"):
        show_stats(load_sessions())
        print()
    else:
        run()
