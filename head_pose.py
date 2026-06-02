import cv2
import numpy as np
import mediapipe as mp
import os
import urllib.request
import shared
import time

# ── Button state ──
_btn = {
    "start": {"rect": None, "hover": False},
    "stop":  {"rect": None, "hover": False},
}
_mouse_pos = [0, 0]

def _mouse_cb(event, x, y, flags, param):
    _mouse_pos[0], _mouse_pos[1] = x, y
    if event == cv2.EVENT_LBUTTONDOWN:
        for name, btn in _btn.items():
            if btn["rect"]:
                bx, by, bw, bh = btn["rect"]
                if bx <= x <= bx + bw and by <= y <= by + bh:
                    if name == "start":
                        shared.state["SHOW_CALIBRATION"] = True
                    elif name == "stop":
                        shared.state["MONITORING_ACTIVE"] = False
                        shared.state["STOP_FLAG"] = True

def _draw_button(frame, label, rect, enabled, hover_color, disabled_color, text_color=(255,255,255)):
    bx, by, bw, bh = rect
    mx, my = _mouse_pos
    hovering = bx <= mx <= bx + bw and by <= my <= by + bh

    if not enabled:
        color = disabled_color
    elif hovering:
        color = tuple(min(255, c + 30) for c in hover_color)
    else:
        color = hover_color

    cv2.rectangle(frame, (bx, by), (bx + bw, by + bh), color, -1)
    cv2.rectangle(frame, (bx, by), (bx + bw, by + bh), (255,255,255) if hovering and enabled else color, 1)
    tw = cv2.getTextSize(label, cv2.FONT_HERSHEY_SIMPLEX, 0.6, 2)[0][0]
    cv2.putText(frame, label, (bx + bw//2 - tw//2, by + bh//2 + 6),
                cv2.FONT_HERSHEY_SIMPLEX, 0.6, text_color if enabled else (100,100,100), 2)

def _draw_home_screen(frame, img_w, img_h):
    overlay = frame.copy()
    cv2.rectangle(overlay, (0, 0), (img_w, img_h), (15, 15, 35), -1)
    frame = cv2.addWeighted(overlay, 0.7, frame, 0.3, 0)

    title = "Auto Proctoring System"
    tw = cv2.getTextSize(title, cv2.FONT_HERSHEY_SIMPLEX, 0.9, 2)[0][0]
    cv2.putText(frame, title, (img_w//2 - tw//2, img_h//2 - 80),
                cv2.FONT_HERSHEY_SIMPLEX, 0.9, (255, 255, 255), 2)

    lines = [
        "1. Click START to begin calibration",
        "2. Align your face in the oval",
        "3. Hold still for the countdown",
        "4. Monitoring begins automatically",
    ]
    for i, line in enumerate(lines):
        lw = cv2.getTextSize(line, cv2.FONT_HERSHEY_SIMPLEX, 0.5, 1)[0][0]
        cv2.putText(frame, line, (img_w//2 - lw//2, img_h//2 - 30 + i * 26),
                    cv2.FONT_HERSHEY_SIMPLEX, 0.5, (170, 170, 200), 1)

    bw, bh = 160, 48
    bx, by = img_w//2 - bw//2, img_h//2 + 80
    _btn["start"]["rect"] = (bx, by, bw, bh)
    _draw_button(frame, "▶  START", (bx, by, bw, bh),
                 enabled=True, hover_color=(46, 160, 80), disabled_color=(60,60,60))

    _btn["stop"]["rect"] = None
    return frame

def _draw_summary_screen(frame, img_w, img_h):
    import detection as det

    overlay = frame.copy()
    cv2.rectangle(overlay, (0, 0), (img_w, img_h), (15, 15, 35), -1)
    frame = cv2.addWeighted(overlay, 0.85, frame, 0.15, 0)

    cv2.putText(frame, "SESSION SUMMARY",
                (img_w//2 - 140, 50), cv2.FONT_HERSHEY_SIMPLEX, 0.9, (255,255,255), 2)
    cv2.line(frame, (40, 65), (img_w - 40, 65), (80,80,80), 1)

    import datetime
    if det.start_time:
        elapsed = datetime.datetime.now() - det.start_time
        secs = int(elapsed.total_seconds())
        dur = f"{secs//60}m {secs%60}s"
    else:
        dur = "N/A"

    rows = [
        ("Monitoring duration",  dur,                          (200,200,200)),
        ("Head turned sideways", str(det.look_sideways_count), (80,80,220) if det.look_sideways_count > 0 else (80,200,80)),
        ("Head looking down",    str(det.look_down_count),     (80,80,220) if det.look_down_count > 0 else (80,200,80)),
        ("Audio detections",     str(det.audio_cheat_count),   (80,80,220) if det.audio_cheat_count > 0 else (80,200,80)),
        ("Max suspicion score",  f"{det.max_cheat_percent:.0%}",(80,80,220) if det.max_cheat_percent >= 0.6 else (80,200,80)),
    ]

    for i, (label, value, vc) in enumerate(rows):
        y = 100 + i * 36
        cv2.putText(frame, label, (50, y), cv2.FONT_HERSHEY_SIMPLEX, 0.6, (160,160,160), 1)
        vw = cv2.getTextSize(value, cv2.FONT_HERSHEY_SIMPLEX, 0.65, 2)[0][0]
        cv2.putText(frame, value, (img_w - 50 - vw, y), cv2.FONT_HERSHEY_SIMPLEX, 0.65, vc, 2)

    cv2.line(frame, (40, 290), (img_w - 40, 290), (80,80,80), 1)

    if det.max_cheat_percent >= 0.6:
        verdict, vc = "SUSPICIOUS ACTIVITY DETECTED", (80, 80, 220)
    elif det.max_cheat_percent > 0.2:
        verdict, vc = "MINOR SUSPICIOUS ACTIVITY", (80, 180, 220)
    else:
        verdict, vc = "CLEAN SESSION", (80, 200, 80)

    vw = cv2.getTextSize(verdict, cv2.FONT_HERSHEY_SIMPLEX, 0.75, 2)[0][0]
    cv2.putText(frame, verdict, (img_w//2 - vw//2, 330),
                cv2.FONT_HERSHEY_SIMPLEX, 0.75, vc, 2)

    bw, bh = 180, 44
    bx, by = img_w//2 - bw//2, img_h - 70
    _btn["start"]["rect"] = (bx, by, bw, bh)
    _draw_button(frame, "▶  NEW SESSION", (bx, by, bw, bh),
                 enabled=True, hover_color=(46,160,80), disabled_color=(60,60,60))
    _btn["stop"]["rect"] = None
    return frame

def pose():
    BaseOptions = mp.tasks.BaseOptions
    FaceLandmarker = mp.tasks.vision.FaceLandmarker
    FaceLandmarkerOptions = mp.tasks.vision.FaceLandmarkerOptions
    VisionRunningMode = mp.tasks.vision.RunningMode

    model_path = "face_landmarker.task"
    if not os.path.exists(model_path):
        print("Downloading face landmarker model...")
        url = "https://storage.googleapis.com/mediapipe-models/face_landmarker/face_landmarker/float16/1/face_landmarker.task"
        urllib.request.urlretrieve(url, model_path)

    options = FaceLandmarkerOptions(
        base_options=BaseOptions(model_asset_path=model_path),
        running_mode=VisionRunningMode.IMAGE,
        num_faces=1
    )

    cap = cv2.VideoCapture(0)
    print("Camera started!")

    cv2.namedWindow("Auto Proctoring System")
    cv2.setMouseCallback("Auto Proctoring System", _mouse_cb)

    app_state = "home"
    shared.state["SHOW_CALIBRATION"] = False

    aligned_frames = 0
    ALIGN_NEEDED = 10
    countdown_start = None
    COUNTDOWN_SECS = 2

    # ✅ Baseline angles captured at calibration
    baseline_x = 0
    baseline_y = 0

    try:
        landmarker = FaceLandmarker.create_from_options(options)
    except Exception as e:
        print(f"Failed to create landmarker: {e}")
        return

    try:
        while True:
            ret, frame = cap.read()
            if not ret:
                break

            frame = cv2.flip(frame, 1)
            img_h, img_w = frame.shape[:2]
            cx, cy = img_w // 2, img_h // 2
            oval_rx = img_w // 5
            oval_ry = int(img_h * 0.38)

            # ── State transitions ──
            if app_state == "home" and shared.state.get("SHOW_CALIBRATION"):
                app_state = "calibration"
                shared.state["SHOW_CALIBRATION"] = False
                aligned_frames = 0
                countdown_start = None

            if app_state != "summary" and shared.state.get("STOP_FLAG"):
                app_state = "summary"
                shared.state["MONITORING_ACTIVE"] = False

            if app_state == "summary" and shared.state.get("SHOW_CALIBRATION"):
                shared.state.update({
                    "X_AXIS_CHEAT": 0, "Y_AXIS_CHEAT": 0,
                    "AUDIO_CHEAT": 0,  "SUS_COUNT": 0,
                    "CALIBRATION_DONE": False, "MONITORING_ACTIVE": False,
                    "STOP_FLAG": False, "SHOW_CALIBRATION": False,
                })
                import detection as det
                det.look_sideways_count = 0; det.look_down_count = 0
                det.audio_cheat_count = 0;  det.max_cheat_percent = 0
                det.suspicious_events = [];  det.start_time = None
                # ✅ Reset baselines for new session
                baseline_x = 0
                baseline_y = 0
                app_state = "calibration"
                aligned_frames = 0
                countdown_start = None

            # ── HOME SCREEN ──
            if app_state == "home":
                frame = _draw_home_screen(frame, img_w, img_h)
                cv2.imshow("Auto Proctoring System", frame)
                key = cv2.waitKey(30) & 0xFF
                if key in (27, ord('q')):
                    break
                continue

            # ── SUMMARY SCREEN ──
            if app_state == "summary":
                frame = _draw_summary_screen(frame, img_w, img_h)
                cv2.imshow("Auto Proctoring System", frame)
                key = cv2.waitKey(30) & 0xFF
                if key in (27, ord('q')):
                    break
                continue

            # ── Run face detection ──
            rgb_frame = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
            mp_image = mp.Image(image_format=mp.ImageFormat.SRGB, data=rgb_frame)
            try:
                result = landmarker.detect(mp_image)
            except RuntimeError:
                break

            face_inside = False
            x_angle = y_angle = 0
            nose_2d = (0, 0)
            nose_3d = (0, 0, 0)
            nose_3d_proj = None

            if result.face_landmarks:
                landmarks = result.face_landmarks[0]
                nose_lm = landmarks[1]
                nose_x = int(nose_lm.x * img_w)
                nose_y = int(nose_lm.y * img_h)
                oval_val = ((nose_x - cx) / oval_rx)**2 + ((nose_y - cy) / oval_ry)**2
                face_inside = oval_val <= 1.0

                face_2d, face_3d = [], []
                for idx in [1, 33, 61, 199, 263, 291]:
                    lm = landmarks[idx]
                    x, y = int(lm.x * img_w), int(lm.y * img_h)
                    face_2d.append([x, y])
                    face_3d.append([x, y, lm.z * 3000])
                    if idx == 1:
                        nose_2d = (lm.x * img_w, lm.y * img_h)
                        nose_3d = (lm.x * img_w, lm.y * img_h, lm.z * 3000)

                face_2d = np.array(face_2d, dtype=np.float64)
                face_3d = np.array(face_3d, dtype=np.float64)
                focal = img_w
                cam_mtx = np.array([[focal,0,img_w/2],[0,focal,img_h/2],[0,0,1]], dtype=np.float64)
                dist = np.zeros((4,1), dtype=np.float64)
                _, rot, trans = cv2.solvePnP(face_3d, face_2d, cam_mtx, dist)
                rmat, _ = cv2.Rodrigues(rot)
                angles, _, _, _, _, _ = cv2.RQDecomp3x3(rmat)
                x_angle = angles[0] * 360
                y_angle = angles[1] * 360
                nose_3d_proj, _ = cv2.projectPoints(
                    np.array([nose_3d], dtype=np.float64), rot, trans, cam_mtx, dist)

            # ── CALIBRATION SCREEN ──
            if app_state == "calibration":
                overlay = frame.copy()
                cv2.rectangle(overlay, (0,0), (img_w,img_h), (0,0,0), -1)
                frame = cv2.addWeighted(overlay, 0.35, frame, 0.65, 0)

                face_ok = (face_inside and result.face_landmarks is not None)

                if face_ok:
                    aligned_frames += 1
                else:
                    aligned_frames = 0
                    countdown_start = None

                if aligned_frames >= ALIGN_NEEDED and countdown_start is None:
                    countdown_start = time.time()

                oval_color = ((0,60,220) if aligned_frames == 0
                              else (0,200,255) if countdown_start is None
                              else (0,220,80))

                cv2.ellipse(frame, (cx,cy), (oval_rx,oval_ry), 0, 0, 360, oval_color, 3)
                sh_y = cy + oval_ry + 30
                cv2.line(frame, (cx-oval_rx-40, sh_y), (cx-oval_rx+20, sh_y), oval_color, 2)
                cv2.line(frame, (cx+oval_rx-20, sh_y), (cx+oval_rx+40, sh_y), oval_color, 2)

                if not result.face_landmarks:
                    msg, mc = "No face detected — move closer", (0,60,220)
                elif not face_inside:
                    msg, mc = "Move your face into the oval", (0,60,220)
                elif countdown_start is None:
                    msg, mc = "Face detected! Hold still...", (0,200,255)
                else:
                    elapsed = time.time() - countdown_start
                    remaining = COUNTDOWN_SECS - elapsed
                    if remaining > 0:
                        msg, mc = f"Starting in {int(remaining)+1}...", (0,220,80)
                        num = str(int(remaining)+1)
                        nw = cv2.getTextSize(num, cv2.FONT_HERSHEY_SIMPLEX, 5, 8)[0][0]
                        cv2.putText(frame, num, (img_w//2-nw//2, cy+50),
                                    cv2.FONT_HERSHEY_SIMPLEX, 5, (0,220,80), 8)
                    else:
                        # ✅ Capture baseline angles at moment calibration completes
                        baseline_x = x_angle
                        baseline_y = y_angle
                        shared.state["CALIBRATION_DONE"] = True
                        shared.state["MONITORING_ACTIVE"] = True
                        app_state = "monitoring"
                        msg, mc = "GO!", (0,220,80)
                        print("\033[92m" + "✅ CALIBRATION DONE — MONITORING ACTIVE!" + "\033[0m")
                        print(f"   Baseline angles — X: {baseline_x:.1f}°  Y: {baseline_y:.1f}°")

                title = "Position Setup"
                tw = cv2.getTextSize(title, cv2.FONT_HERSHEY_SIMPLEX, 0.9, 2)[0][0]
                cv2.putText(frame, title, (img_w//2-tw//2, 40),
                            cv2.FONT_HERSHEY_SIMPLEX, 0.9, (255,255,255), 2)
                mw = cv2.getTextSize(msg, cv2.FONT_HERSHEY_SIMPLEX, 0.7, 2)[0][0]
                cv2.putText(frame, msg, (img_w//2-mw//2, img_h-30),
                            cv2.FONT_HERSHEY_SIMPLEX, 0.7, mc, 2)

                bw, bh = 120, 36
                bx, by = img_w - bw - 15, 15
                _btn["stop"]["rect"] = (bx, by, bw, bh)
                _draw_button(frame, "⏹ STOP", (bx,by,bw,bh),
                             enabled=True, hover_color=(180,50,50), disabled_color=(60,60,60))
                _btn["start"]["rect"] = None

            # ── MONITORING SCREEN ──
            elif app_state == "monitoring":
                if result.face_landmarks:
                    # ✅ Use relative angles from baseline
                    rel_x = x_angle - baseline_x
                    rel_y = y_angle - baseline_y

                    if not face_inside:
                        text, tc = "FACE OUT OF FRAME!", (0,0,220)
                        shared.state["X_AXIS_CHEAT"] = 1
                        shared.state["Y_AXIS_CHEAT"] = 0
                    elif rel_y < -25:
                        text, tc = "Looking Left", (0,0,220)
                        shared.state["X_AXIS_CHEAT"] = 1
                        shared.state["Y_AXIS_CHEAT"] = 0
                    elif rel_y > 25:
                        text, tc = "Looking Right", (0,0,220)
                        shared.state["X_AXIS_CHEAT"] = 1
                        shared.state["Y_AXIS_CHEAT"] = 0
                    elif rel_x < -20:
                        text, tc = "Looking Down", (0,0,220)
                        shared.state["Y_AXIS_CHEAT"] = 1
                        shared.state["X_AXIS_CHEAT"] = 0
                    else:
                        text, tc = "Forward", (0,200,60)
                        shared.state["X_AXIS_CHEAT"] = 0
                        shared.state["Y_AXIS_CHEAT"] = 0

                    if nose_3d_proj is not None:
                        p1 = (int(nose_2d[0]), int(nose_2d[1]))
                        p2 = (int(nose_3d_proj[0][0][0]), int(nose_3d_proj[0][0][1]))
                        cv2.line(frame, p1, p2, (255,0,0), 2)

                    cv2.putText(frame, text, (20,50), cv2.FONT_HERSHEY_SIMPLEX, 1.3, tc, 2)
                    # ✅ Show relative angles for easier debugging
                    cv2.putText(frame, f"X:{int(rel_x)} Y:{int(rel_y)}",
                                (20,90), cv2.FONT_HERSHEY_SIMPLEX, 0.6, (255,255,0), 2)
                else:
                    cv2.putText(frame, "No face detected!", (20,50),
                                cv2.FONT_HERSHEY_SIMPLEX, 1.3, (0,0,220), 2)
                    shared.state["X_AXIS_CHEAT"] = 1
                    shared.state["Y_AXIS_CHEAT"] = 0

                oval_color = (0,200,60) if face_inside else (0,0,220)
                cv2.ellipse(frame, (cx,cy), (oval_rx,oval_ry), 0, 0, 360, oval_color, 2)

                audio_color = (0,200,60) if shared.state["AUDIO_CHEAT"]==0 else (0,0,220)
                audio_text  = "Audio OK" if shared.state["AUDIO_CHEAT"]==0 else "⚠ Audio Detected!"
                cv2.putText(frame, audio_text, (20, img_h-20),
                            cv2.FONT_HERSHEY_SIMPLEX, 0.6, audio_color, 2)

                score = (shared.state["X_AXIS_CHEAT"] +
                         shared.state["Y_AXIS_CHEAT"] +
                         shared.state["AUDIO_CHEAT"])
                score_color = (0,200,60) if score == 0 else (0,140,255) if score == 1 else (0,0,220)
                cv2.putText(frame, f"Flags: {score}/3",
                            (img_w-160,30), cv2.FONT_HERSHEY_SIMPLEX, 0.65, score_color, 2)

                if score >= 2:
                    warn = "!! SUSPICIOUS ACTIVITY !!"
                    ww = cv2.getTextSize(warn, cv2.FONT_HERSHEY_SIMPLEX, 0.8, 2)[0][0]
                    cv2.rectangle(frame, (0, img_h//2 - 30), (img_w, img_h//2 + 30), (0,0,180), -1)
                    cv2.putText(frame, warn, (img_w//2 - ww//2, img_h//2 + 10),
                                cv2.FONT_HERSHEY_SIMPLEX, 0.8, (255,255,255), 2)

                bw, bh = 120, 36
                bx, by = img_w - bw - 15, 15
                _btn["stop"]["rect"] = (bx, by, bw, bh)
                _draw_button(frame, "⏹ STOP", (bx,by,bw,bh),
                             enabled=True, hover_color=(180,50,50), disabled_color=(60,60,60))
                _btn["start"]["rect"] = None

            cv2.imshow("Auto Proctoring System", frame)
            key = cv2.waitKey(5) & 0xFF

            try:
                win_prop = cv2.getWindowProperty("Auto Proctoring System", cv2.WND_PROP_AUTOSIZE)
            except Exception:
                win_prop = -1

            if win_prop < 0:
                shared.state["STOP_FLAG"] = True
                shared.state["FORCE_EXIT"] = True
                break

            if key in (27, ord('q'), ord('Q'), 3):
                if app_state in ("home", "summary"):
                    shared.state["FORCE_EXIT"] = True
                    break
                else:
                    shared.state["STOP_FLAG"] = True

            if shared.state.get("STOP_FLAG") and app_state not in ("home", "summary"):
                shared.state["MONITORING_ACTIVE"] = False
                app_state = "summary"
                shared.state["STOP_FLAG"] = False

    finally:
        cap.release()
        cv2.destroyAllWindows()
        try:
            landmarker.close()
        except Exception:
            pass