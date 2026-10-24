import asyncio
import csv
import os
import threading
import time
from datetime import datetime

from bleak import BleakScanner, BleakClient
from ultralytics import YOLO
from stages import load_bed_zone, classify_stage

# Run from inside the jetson folder, inside the container:
#   pip install bleak
#   python main.py

ALERT_UUID = "19b10001-e8f2-537e-4f6c-d104768a1214"
BUTTON_UUID = "19b10002-e8f2-537e-4f6c-d104768a1214"

STABLE_FRAMES = 15                     # frames a stage must last before we accept it
ALERT_STAGES = {"edge", "out_of_bed"}  # stages that set off the bedside alarm
LOG_FILE = "../analysis/events.csv"


class BedUnit:
    """Keeps a BLE connection to the Arduino running in a background thread,
    and reconnects by itself if the link drops."""

    def __init__(self):
        self.loop = asyncio.new_event_loop()
        self.client = None
        self.acknowledged = threading.Event()
        threading.Thread(target=self._run, daemon=True).start()

    def _run(self):
        asyncio.set_event_loop(self.loop)
        self.loop.run_until_complete(self._keep_connected())

    async def _keep_connected(self):
        while True:
            try:
                device = await BleakScanner.find_device_by_name("BedUnit", timeout=10)
                if device is None:
                    print("[BLE] BedUnit not found, retrying...")
                    continue
                async with BleakClient(device) as client:
                    await client.start_notify(BUTTON_UUID, self._on_button)
                    self.client = client
                    print("[BLE] Connected to BedUnit")
                    while client.is_connected:
                        await asyncio.sleep(1)
            except Exception as e:
                print(f"[BLE] Error: {e}")
            self.client = None
            print("[BLE] Disconnected, reconnecting...")
            await asyncio.sleep(2)

    def _on_button(self, sender, data):
        if data[0] == 1:
            self.acknowledged.set()

    def send(self, value):
        """Send 1 (alarm on) or 0 (alarm off). Returns True if it got through."""
        if self.client is None:
            print("[BLE] Not connected - alert not delivered")
            return False
        future = asyncio.run_coroutine_threadsafe(
            self.client.write_gatt_char(ALERT_UUID, bytes([value])), self.loop
        )
        try:
            future.result(timeout=3)
            return True
        except Exception as e:
            print(f"[BLE] Send failed: {e}")
            return False


def log_event(event, stage, detail=""):
    """Append one event to the local CSV log (no images, just the event)."""
    os.makedirs(os.path.dirname(LOG_FILE), exist_ok=True)
    new_file = not os.path.exists(LOG_FILE)
    with open(LOG_FILE, "a", newline="") as f:
        writer = csv.writer(f)
        if new_file:
            writer.writerow(["timestamp", "event", "stage", "detail"])
        writer.writerow([datetime.now().isoformat(timespec="seconds"), event, stage, detail])


def main():
    model = YOLO("../yolov8n-pose.engine")
    bed = load_bed_zone("bed_zone.json")
    unit = BedUnit()

    current_stage = None   # the accepted (debounced) stage
    candidate = None       # the stage we're currently counting
    count = 0
    alarm_active = False   # alarm is currently going off on the bedside unit
    silenced = False       # staff acknowledged; stay quiet until they're back in bed
    alert_time = None

    print("Running - press Ctrl+C to stop")
    for result in model.predict(source=0, stream=True, verbose=False):
        stage = None
        if result.keypoints is not None and len(result.keypoints.xy) > 0:
            stage, _, _ = classify_stage(
                result.keypoints.xy[0].tolist(),
                result.keypoints.conf[0].tolist(),
                bed,
            )

        # If we can't see the person (None), keep the last stage instead of changing it
        if stage is not None:
            if stage == candidate:
                count += 1
            else:
                candidate = stage
                count = 1

            # Debouncing: only accept a new stage once it has lasted STABLE_FRAMES
            if count >= STABLE_FRAMES and stage != current_stage:
                print(f"Stage: {current_stage} -> {stage}")
                log_event("stage_change", stage)
                current_stage = stage

                if stage not in ALERT_STAGES:
                    silenced = False   # back in bed, so the alarm is armed again
                elif unit.client is None:
                    print("Bed exit detected but bedside unit not connected - will send when it is")

        # Send the alert while they're out of bed, as soon as the bedside unit is connected
        if current_stage in ALERT_STAGES and not alarm_active and not silenced and unit.client is not None:
            unit.acknowledged.clear()
            if unit.send(1):
                alarm_active = True
                alert_time = time.time()
                print("ALERT sent to bedside unit")
                log_event("alert", current_stage, "delivered")

        # Staff pressed the button on the bedside unit
        if alarm_active and unit.acknowledged.is_set():
            response = time.time() - alert_time
            print(f"Acknowledged after {response:.1f} s")
            log_event("acknowledged", current_stage, f"{response:.1f}")
            alarm_active = False
            silenced = True
            unit.acknowledged.clear()


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        print("\nStopped")