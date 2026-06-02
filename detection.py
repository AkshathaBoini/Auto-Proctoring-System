import shared
import time
import platform
import threading
import matplotlib.pyplot as plt
from datetime import datetime

CHEAT_THRESH = 0.6
PERCENTAGE_CHEAT = 0
XDATA = []
YDATA = []

start_time = None
look_sideways_count = 0
look_down_count = 0
audio_cheat_count = 0
max_cheat_percent = 0
suspicious_events = []

# ── Timing constants (all in seconds) ──
BEEP_AFTER_SECS   = 3.0   # beep if same violation lasts longer than this
BEEP_REPEAT_SECS  = 3.0   # repeat beep every this many seconds while violation continues
KILL_COOLDOWN     = 10.0  # minimum gap between chrome kills
BEEP_MIC_COOLDOWN = 1.5   # ✅ NEW: seconds to mute mic after a beep

# ── Per-flag continuous timers ──
_audio_start    = None
_head_start     = None
_last_beep_time = 0
_last_kill_time = 0

def _beep(freq=1000, duration=600):
    """Non-blocking beep — also sets mic cooldown to avoid self-triggering."""
    try:
        if platform.system() == 'Windows':
            import winsound
            # ✅ Set cooldown BEFORE beep fires so mic is muted during playback
            shared.state["BEEP_COOLDOWN"] = time.time() + BEEP_MIC_COOLDOWN
            threading.Thread(
                target=lambda: winsound.Beep(freq, duration),
                daemon=True
            ).start()
    except Exception:
        pass

def process():
    global PERCENTAGE_CHEAT
    global look_sideways_count, look_down_count
    global audio_cheat_count, max_cheat_percent
    global start_time, suspicious_events
    global _audio_start, _head_start
    global _last_beep_time, _last_kill_time

    print("Detection thread waiting for calibration...")
    while not shared.state["MONITORING_ACTIVE"]:
        time.sleep(0.2)

    print(f"✅ Monitoring started!")
    print(f"   Beep triggers after  : {BEEP_AFTER_SECS}s of continuous violation")
    print(f"   Beep repeats every   : {BEEP_REPEAT_SECS}s while violation continues")
    print(f"   Chrome kill cooldown : {KILL_COOLDOWN}s between kills")

    start_time = datetime.now()
    prev_x = prev_y = prev_audio = 0
    prev_percentage = -1

    while True:
        x = shared.state["X_AXIS_CHEAT"]
        y = shared.state["Y_AXIS_CHEAT"]
        a = shared.state["AUDIO_CHEAT"]
        now = time.time()

        PERCENTAGE_CHEAT = (x + y + a) / 3

        if PERCENTAGE_CHEAT > max_cheat_percent:
            max_cheat_percent = PERCENTAGE_CHEAT

        current_time = datetime.now().strftime("%H:%M:%S")

        # ── Print status changes ──
        if PERCENTAGE_CHEAT != prev_percentage:
            if PERCENTAGE_CHEAT > 0:
                status = []
                if x: status.append("Head turned")
                if y: status.append("Looking down")
                if a: status.append("Audio detected")
                print(f"[{current_time}] ⚠️  {' | '.join(status)} — Score: {PERCENTAGE_CHEAT:.2f}")
            else:
                if prev_percentage > 0:
                    print(f"[{current_time}] ✅ All clear")
        prev_percentage = PERCENTAGE_CHEAT

        # ── Track rising edges for event log ──
        if x == 1 and prev_x == 0:
            look_sideways_count += 1
            suspicious_events.append(f"[{current_time}] Head turned sideways")
            print("\033[91m" + "🚨 Head turned detected!" + "\033[0m")

        if y == 1 and prev_y == 0:
            look_down_count += 1
            suspicious_events.append(f"[{current_time}] Head looking down")
            print("\033[91m" + "🚨 Looking down detected!" + "\033[0m")

        if a == 1 and prev_audio == 0:
            audio_cheat_count += 1
            suspicious_events.append(f"[{current_time}] Audio/talking detected")
            print("\033[91m" + "🚨 Audio detected!" + "\033[0m")

        prev_x, prev_y, prev_audio = x, y, a

        # ── Per-flag continuous timers ──
        if a == 1:
            if _audio_start is None:
                _audio_start = now
        else:
            _audio_start = None

        head_flag = 1 if (x == 1 or y == 1) else 0
        if head_flag == 1:
            if _head_start is None:
                _head_start = now
        else:
            _head_start = None

        # ── Beep logic ──
        audio_duration = (now - _audio_start) if _audio_start else 0
        head_duration  = (now - _head_start)  if _head_start  else 0
        max_duration   = max(audio_duration, head_duration)

        if max_duration >= BEEP_AFTER_SECS:
            if (now - _last_beep_time) >= BEEP_REPEAT_SECS:
                which = []
                if audio_duration >= BEEP_AFTER_SECS:
                    which.append(f"audio {audio_duration:.1f}s")
                if head_duration >= BEEP_AFTER_SECS:
                    which.append(f"head {head_duration:.1f}s")
                print("\033[91m" + f"🔔 BEEP — continuous violation: {', '.join(which)}" + "\033[0m")
                _beep(freq=1000, duration=700)  # ✅ cooldown is set inside _beep()
                _last_beep_time = now

        # ── Kill Chrome only when combined score is high, with cooldown ──
        if PERCENTAGE_CHEAT > CHEAT_THRESH:
            if (now - _last_kill_time) > KILL_COOLDOWN:
                import os
                os.system("taskkill /F /IM chrome.exe >nul 2>&1")
                print("\033[91m" + "[Action] Chrome terminated." + "\033[0m")
                _last_kill_time = now

        if shared.state.get("STOP_FLAG"):
            break

        time.sleep(0.1)


def print_summary():
    end_time = datetime.now()
    duration = end_time - start_time if start_time else None

    print("\n" + "=" * 50)
    print("         PROCTORING SESSION SUMMARY")
    print("=" * 50)

    if duration:
        total_seconds = int(duration.total_seconds())
        print(f"Total monitoring time : {total_seconds // 60} min {total_seconds % 60} sec")
    else:
        print("Total monitoring time : 0 min 0 sec (calibration not completed)")

    print(f"Head turned sideways  : {look_sideways_count} times")
    print(f"Head looking down     : {look_down_count} times")
    print(f"Audio detections      : {audio_cheat_count} times")
    print(f"Max cheat percentage  : {max_cheat_percent:.2f}")
    print("-" * 50)

    if suspicious_events:
        print("SUSPICIOUS EVENTS LOG:")
        for event in suspicious_events:
            print(f"  {event}")
    else:
        print("No suspicious events recorded.")

    print("-" * 50)

    if max_cheat_percent >= CHEAT_THRESH:
        print("\033[91m" + "FINAL VERDICT: SUSPICIOUS ACTIVITY DETECTED" + "\033[0m")
    elif max_cheat_percent > 0.2:
        print("\033[93m" + "FINAL VERDICT: MINOR SUSPICIOUS ACTIVITY" + "\033[0m")
    else:
        print("\033[92m" + "FINAL VERDICT: CLEAN — No suspicious activity" + "\033[0m")

    print("=" * 50)


def run_detection():
    plt.ion()
    fig, axes = plt.subplots()
    axes.set_xlim(0, 200)
    axes.set_ylim(0, 1)
    line, = axes.plot([], [], 'r-', linewidth=2)
    plt.title("Suspicious Behaviour Detection")
    plt.xlabel("Time")
    plt.ylabel("Cheat Probability")
    plt.axhline(y=0.6, color='orange', linestyle='--', label='Threshold')
    plt.legend()

    try:
        while True:
            YDATA.append(PERCENTAGE_CHEAT)
            XDATA.append(XDATA[-1] + 1 if XDATA else 0)
            if len(XDATA) > 200:
                XDATA.pop(0)
                YDATA.pop(0)
            line.set_xdata(list(range(len(YDATA))))
            line.set_ydata(YDATA)
            axes.set_xlim(0, max(len(YDATA), 50))
            plt.draw()
            plt.pause(0.05)
    except KeyboardInterrupt:
        print_summary()