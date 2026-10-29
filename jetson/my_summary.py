import csv

alerts = 0 

with open("/app/analysis/events.csv") as f:
    reader = csv.DictReader(f)
    for row in reader:
        if row["event"] == "alert":
            alerts += 1

print(alerts)
        
 