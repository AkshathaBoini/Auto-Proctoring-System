import audio
import audio1
import head_pose
import detection
import threading as th
import shared
import os
import time

print("\033[92m" + "=" * 50 + "\033[0m")
print("\033[92m" + "   AUTO PROCTORING SYSTEM" + "\033[0m")
print("\033[92m" + "=" * 50 + "\033[0m")
print("\033[93m" + "Use the buttons in the camera window to control." + "\033[0m")
print("\033[93m" + "Press ESC or Q in camera window to quit." + "\033[0m")
print("\033[93m" + "Ctrl+C in terminal also stops the app." + "\033[0m")
print()

# Start background threads
th.Thread(target=audio.sound,        daemon=True, name="audio").start()
th.Thread(target=audio1.sound,       daemon=True, name="speech").start()
th.Thread(target=detection.process,  daemon=True, name="detection").start()

# Watchdog thread — force kills the whole process when STOP_FLAG is set
# This is the only reliable way to stop sd.sleep() and other blocking calls
def watchdog():
    time.sleep(2)
    while True:
        if shared.state.get("FORCE_EXIT"):
            os._exit(0)   # instant kill — no delay
        time.sleep(0.05)

th.Thread(target=watchdog, daemon=True, name="watchdog").start()

# Camera runs on main thread (required by OpenCV on Windows)
try:
    head_pose.pose()
except KeyboardInterrupt:
    shared.state["STOP_FLAG"] = True
    shared.state["FORCE_EXIT"] = True

# Always print summary before exiting
detection.print_summary()
os._exit(0)