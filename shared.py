state = {
    "X_AXIS_CHEAT": 0,
    "Y_AXIS_CHEAT": 0,
    "AUDIO_CHEAT": 0,
    "SUS_COUNT": 0,
    "CALIBRATION_DONE": False,
    "MONITORING_ACTIVE": False,
    "STOP_FLAG": False,
    "START_CAMERA": False,
    "FORCE_EXIT": False,
    "SHOW_CALIBRATION": False,
}

def __getattr__(name):
    if name in state:
        return state[name]
    raise AttributeError(name)