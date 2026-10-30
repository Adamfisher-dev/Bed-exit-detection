import csv
import os
import requests
from datetime import date,datetime, timedelta
summary_key = os.environ.get("THINGSPEAK_SUMMARY_KEY")

alerts = 0 
acknowledged = 0
average = 0
response = []
now = datetime.now()
twelve_hour= timedelta(hours=12)
cut_off = now - twelve_hour

with open("/app/analysis/events.csv") as f:
    reader = csv.DictReader(f)
    for row in reader:
        row_time = datetime.fromisoformat(row["timestamp"])
        if row_time < cut_off:
            continue
        if row["event"] == "alert":
            alerts += 1
        elif row["event"] == "acknowledged":
            acknowledged += 1
            response.append(float(row["detail"]))

unacknowledged = alerts - acknowledged               

print(f"Unacknowledged: {unacknowledged}")
print(f"Acknowledged: {acknowledged}")
print(f"Total alerts: {alerts}")

if response:
    average = sum(response) / len(response)
    print(f"Average response time: {round(average, 1)}s")

with open("/app/analysis/nightly_summary.csv", "a" ) as f:
    writer = csv.writer(f)
    writer.writerow([date.today(), alerts, acknowledged, unacknowledged, average])
      
r = requests.post("https://api.thingspeak.com/update", data={"api_key": summary_key,
                                                             "field1": alerts,
                                                             "field2": acknowledged,
                                                             "field3": unacknowledged,
                                                             "field4": average}, timeout=5)
if r.text == "0":
    print("rejected")
else:
    print("Uploaded")
