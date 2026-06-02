import sounddevice as sd
import numpy as np
import shared
import time

# From mic test (blocksize=512):
# Silence : 0.08 - 0.29
# Voice   : 1.0 - 1.5+
SOUND_AMPLITUDE_THRESHOLD = 0.02   # Between silence (0.29) and voice (1.0)
CONSECUTIVE_COUNT = 4              # ~0.2s sustained sound to confirm

DEBUG_VOLUME = True

def print_sound(indata, frames, time_info, status):
    volume_norm = np.sqrt(np.mean(indata**2))  # ✅ FIXED: RMS instead of norm*10

    # ✅ NEW: ignore mic input right after a beep to avoid self-triggering
    if time.time() < shared.state.get("BEEP_COOLDOWN", 0):
        return

    if DEBUG_VOLUME and volume_norm > 0.05:
        marker = "🔊 DETECTED" if volume_norm > SOUND_AMPLITUDE_THRESHOLD else ""
        print(f"[MIC] vol={volume_norm:.3f}  thresh={SOUND_AMPLITUDE_THRESHOLD}  {marker}", end="\r")

    if not shared.state["MONITORING_ACTIVE"]:
        return

    if volume_norm > SOUND_AMPLITUDE_THRESHOLD:
        shared.state["SUS_COUNT"] += 1
        if shared.state["SUS_COUNT"] >= CONSECUTIVE_COUNT:
            if shared.state["AUDIO_CHEAT"] == 0:
                print("\n\033[93m" + f"🔊 Audio Detected! Volume: {round(volume_norm, 3)}" + "\033[0m")
            shared.state["AUDIO_CHEAT"] = 1
    else:
        shared.state["SUS_COUNT"] = max(0, shared.state["SUS_COUNT"] - 1)
        if shared.state["SUS_COUNT"] == 0:
            if shared.state["AUDIO_CHEAT"] == 1:
                print("\n\033[92m" + "✅ Audio cleared" + "\033[0m")
            shared.state["AUDIO_CHEAT"] = 0

def sound():
    print("Microphone monitoring started!")
    with sd.InputStream(callback=print_sound,
                       channels=1,
                       samplerate=44100,
                       blocksize=512):
        while not shared.state.get("STOP_FLAG"):
            try:
                sd.sleep(50)
            except Exception:
                break