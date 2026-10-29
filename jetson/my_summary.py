import csv

alerts = 0 
acknowledged = 0
response = []

with open("/app/analysis/events.csv") as f:
    reader = csv.DictReader(f)
    for row in reader:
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

        
 