# 🎓 Auto Proctoring System

An AI-driven automated online exam proctoring system that monitors student behavior in real time using computer vision and audio detection.

## 🚀 Features
- Real time head pose estimation and tracking
- Face boundary box — alerts when face goes out of frame
- Audio detection for suspicious talking
- Cheat probability calculation updated every 0.1 seconds
- Real time suspicious behaviour graph
- Automatic exam cancellation when cheat threshold exceeded
- Detailed session summary with event log and final verdict

## 🛠️ Tech Stack
- Python
- OpenCV — real time video processing
- Mediapipe — face landmark detection and head pose estimation
- Matplotlib — real time behaviour graph
- SoundDevice — audio monitoring
- SpeechRecognition — speech detection
- Multi-threading — concurrent monitoring

## 📁 File Structure
- **run.py** — main entry point, launches all threads
- **head_pose.py** — webcam + face detection + head pose
- **audio.py** — microphone amplitude monitoring
- **audio1.py** — speech recognition detection
- **detection.py** — cheat calculation + graph + summary
- **shared.py** — shared variables between modules

## 🔍 How It Works
1. System opens webcam and microphone simultaneously
2. Face boundary box shown — student must stay within it
3. Head pose tracked — alerts if looking left, right, or down
4. Audio monitored — alerts if talking detected
5. Cheat probability calculated every 0.1 seconds
6. If cheat exceeds 0.6 — exam browser closed automatically
7. Press Ctrl+C to end session and view full summary

## 📊 Cheat Probability
- **0.0** — All clear
- **0.33** — One detector triggered
- **0.67** — Two detectors triggered
- **1.0** — All detectors triggered — exam cancelled

## ⚙️ Installation

pip install opencv-python mediapipe numpy matplotlib SpeechRecognition sounddevice pyttsx3

## ▶️ Run

python run.py
