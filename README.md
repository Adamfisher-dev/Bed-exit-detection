# Bed-exit-detection

## How the system works
This bed exit detection system is designed to improve quality of care in hospitals and care homes by sending alerts to staff when a patient moves to the edge of their bed. The system helps prevent falls by alerting them prior to the patient standing so they can get there sooner. The system allows it so no video leaves the room. 

## Hardware
- Jetson Orin Nano
- Webcam
- Arduino Uno R4 WiFi - bedside unit

## How to run it
```bash
bluetoothctl power on
cd Bed-exit-detection
./run_container.sh
pip install bleak
cd jetson
python main.py
```

## Arduino bedside unit
Upload `arduino/bed_unit/bed_unit.ino` using the Arduino IDE.
Libraries needed: ArduinoBLE, LiquidCrystal.

## Nightly summary
Inside the container, from the `jetson` folder:
```bash
python my_summary.py
```

## API keys
Create a `.env` file in the project folder with:
```
THINGSPEAK_KEY=
THINGSPEAK_SUMMARY_KEY=
```
`.env` is listed in `.gitignore`, so the keys are never uploaded to GitHub.
