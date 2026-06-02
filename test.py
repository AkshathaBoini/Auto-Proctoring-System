import sounddevice as sd
import numpy as np
import time

print("=" * 50)
print("  MIC TEST - speak or make any noise")
print("=" * 50)

results = []

def callback(indata, frames, t, status):
    vol1 = np.linalg.norm(indata) * 10        # formula in audio.py
    vol2 = np.linalg.norm(indata)              # raw
    vol3 = np.max(np.abs(indata))              # peak
    results.append((vol1, vol2, vol3))
    print(f"formula*10={vol1:.6f}  raw={vol2:.6f}  peak={vol3:.6f}")

with sd.InputStream(callback=callback, channels=1, samplerate=44100, blocksize=512):
    print("Listening for 10 seconds...\n")
    time.sleep(10)

print("\n--- SUMMARY ---")
if results:
    vols = [r[0] for r in results]
    print(f"Min  : {min(vols):.6f}")
    print(f"Max  : {max(vols):.6f}")
    print(f"Avg  : {sum(vols)/len(vols):.6f}")
else:
    print("No audio captured at all — mic may not be working!")