import asyncio
import csv
import os
import threading
import time
from datetime import datetime

import requests
from bleak import BleakScanner, BleakClient
from ultralytics import YOLO
from stages import load_bed_zone, classify_stage

ALERT_UUID = "19b10001-e8f2-537e-4f6c-d104768a1214"
BUTTON_UUID = "19b10002-e8f2-537e-4f6c-d104768a1214"

STABLE_FRAMES = 15
LOG_FILE = "../analysis/events.csv"
THINGSPEAK_KEY = os.environ.get("THINGSPEAK_KEY")
THINGSPEAK_GAP = 16  # free ThingSpeak only allows one update every 15 seconds

ble_client = None
ble_loop = None
button_pressed = False

cloud_queue = []


def button_callback(sender, data):
    global button_pressed
    if data[0] == 1:
        button_pressed = True


async def ble_connect():
    global ble_client
    while True:
        try:
            device = await BleakScanner.find_device_by_name("BedUnit", timeout=10)
            if device == None:
                print("[BLE] BedUnit not found, trying again...")
                continue

            async with BleakClient(device) as client:
                await client.start_notify(BUTTON_UUID, button_callback)
                ble_client = client
                print("[BLE] Connected to BedUnit")
                while client.is_connected:
                    await asyncio.sleep(1)
        except Exception as e:
            print("BLE Error:", e)

        ble_client = None
        print("[BLE] Disconnected, reconnecting...")
        await asyncio.sleep(2)


def ble_thread():
    asyncio.set_event_loop(ble_loop)
    ble_loop.run_until_complete(ble_connect())

#returns true or dalse so the main loop will know if the alert actually got there
def send_to_arduino(value):
    if ble_client == None:
        print("[BLE] Not connected - alert not delivered")
        return False

    # bluetooth runs on its own thread so the write has to go through that loop
    job = ble_client.write_gatt_char(ALERT_UUID, bytes([value]))
    future = asyncio.run_coroutine_threadsafe(job, ble_loop)
    try:
        future.result(timeout=3)
        return True
    except Exception as e:
        print("[BLE] Send failed:", e)
        return False

#dont send straight away
def send_to_cloud(alert=None, ack=None, response_time=None, confidence=None):
    if THINGSPEAK_KEY == None or THINGSPEAK_KEY == "":
        return
    # only send the fields we have so the charts don't drop to 0
    fields = {}
    if alert != None:
        fields["field1"] = alert
    if ack != None:
        fields["field2"] = ack
    if response_time != None:
        fields["field3"] = response_time
    if confidence != None:
        fields["field4"] = confidence
    cloud_queue.append(fields)

#sends one update at a time and runs in the background
def cloud_thread():
    while True:
        if len(cloud_queue) == 0:
            time.sleep(1)
            continue

        fields = cloud_queue.pop(0)
        data = {"api_key": THINGSPEAK_KEY}
        data.update(fields)

        try:
            r = requests.post("https://api.thingspeak.com/update", data=data, timeout=5)
            if r.text == "0":
                print("[Cloud] ThingSpeak rejected the update")
            else:
                print("[Cloud] Sent to ThingSpeak (entry " + r.text + ")")
        except requests.RequestException as e:
            print("[Cloud] No internet - update not sent:", e)

        time.sleep(THINGSPEAK_GAP)

# saves every event to a .csv so theres a record even without internet
def log_event(event, stage, detail=""):
    folder = os.path.dirname(LOG_FILE)
    if not os.path.exists(folder):
        os.makedirs(folder)

    write_header = False
    if not os.path.exists(LOG_FILE):
        write_header = True

    f = open(LOG_FILE, "a", newline="")
    writer = csv.writer(f)
    if write_header:
        writer.writerow(["timestamp", "event", "stage", "detail"])
    timestamp = datetime.now().strftime("%Y-%m-%dT%H:%M:%S")
    writer.writerow([timestamp, event, stage, detail])
    f.close()


def main():
    global ble_loop
    global button_pressed

# used tensorRT version of the pose model to run faster on the JEtson
    print("Loading model...")
    model = YOLO("../yolov8n-pose.engine")
    bed = load_bed_zone("bed_zone.json")

    ble_loop = asyncio.new_event_loop()
    t1 = threading.Thread(target=ble_thread)
    t1.daemon = True
    t1.start()

    if THINGSPEAK_KEY == None or THINGSPEAK_KEY == "":
        print("[Cloud] No THINGSPEAK_KEY set - cloud upload disabled")
    else:
        t2 = threading.Thread(target=cloud_thread)
        t2.daemon = True
        t2.start()

    current_stage = None
    new_stage = None
    frame_count = 0
    alarm_on = False
    silenced = False
    alert_time = 0
    confidence = 0

    print("Running - press Ctrl+C to stop")

    for result in model.predict(source=0, stream=True, verbose=False):
        stage = None

        if result.keypoints is not None and len(result.keypoints.xy) > 0:
            points = result.keypoints.xy[0].tolist()
            conf = result.keypoints.conf[0].tolist()

            output = classify_stage(points, conf, bed)
            stage = output[0]

            total = 0
            for c in conf:
                total = total + c
            confidence = total / len(conf)

        # print stage

        if stage != None:
            if stage == new_stage:
                frame_count = frame_count + 1
            else:
                new_stage = stage
                frame_count = 1

            # stage has to stay the same for a few frames so it doesn't flicker
            if frame_count >= STABLE_FRAMES and stage != current_stage:
                print("Stage:", current_stage, "->", stage)
                log_event("stage_change", stage)
                current_stage = stage

                if stage == "edge" or stage == "out_of_bed":
                    if ble_client == None:
                        print("Bed exit detected but bedside unit not connected - will send when it is")
                else:
                    silenced = False

        getting_out = current_stage == "edge" or current_stage == "out_of_bed"
        if getting_out and alarm_on == False and silenced == False and ble_client != None:
            button_pressed = False
            sent = send_to_arduino(1)
            if sent:
                alarm_on = True
                alert_time = time.time()
                print("ALERT sent to bedside unit")
                log_event("alert", current_stage, "delivered")
                send_to_cloud(alert=1, confidence=round(confidence, 2))

        if alarm_on and button_pressed:
            response_time = round(time.time() - alert_time, 1)
            print("Acknowledged after", response_time, "seconds")
            log_event("acknowledged", current_stage, str(response_time))
            send_to_cloud(ack=1, response_time=response_time)
            alarm_on = False
            silenced = True
            button_pressed = False


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        print("\nStopped")