import speech_recognition as sr
import platform
import shared
import time

def _beep():
    try:
        if platform.system() == 'Windows':
            import winsound, threading
            threading.Thread(target=lambda: winsound.Beep(2500, 800), daemon=True).start()
    except Exception:
        pass

def sound():
    r = sr.Recognizer()
    r.energy_threshold = 400
    r.dynamic_energy_threshold = True
    r.pause_threshold = 0.5

    while not shared.state["MONITORING_ACTIVE"]:
        time.sleep(0.2)

    print("Speech recognition monitoring started!")
    warning_count = 0

    while True:
        try:
            with sr.Microphone() as source:
                r.adjust_for_ambient_noise(source, duration=0.3)
                try:
                    audio = r.listen(source, timeout=2, phrase_time_limit=3)
                except sr.WaitTimeoutError:
                    continue

            try:
                r.recognize_google(audio)
                warning_count += 1
                print("\033[91m" + f"\n⚠️  Speech detected (warning {warning_count}/3)!" + "\033[0m")
                _beep()
                if warning_count >= 3:
                    import os
                    print("\033[91m" + "🚨 Too many speech violations — closing Chrome." + "\033[0m")
                    os.system("taskkill /F /IM chrome.exe >nul 2>&1")
                    warning_count = 0
            except sr.UnknownValueError:
                pass
            except sr.RequestError:
                pass
        except Exception:
            time.sleep(0.5)
