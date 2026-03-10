import requests
import csv
import time
from datetime import datetime, timedelta
import json

# Setup
url = "https://api.vetengage.xyz/graphql"
token = "pub_UIFZTj4aRMZYo2xSxeYBvZh789jRn7fT" 

# NOTE: found this company ID in the network tab, it's required
comp_id = "3" 
loc_id = "190"

# Service IDs: 102 is New Client, 105 is Returning
services = {
    "new": "102",      
    "returning": "105" 
}

# headers from the browser request
headers = {
    "authority": "api.vetengage.xyz",
    "authorization": f"Bearer {token}",
    "content-type": "application/json",
    "user-agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"
}

# The query structure
# Had to change "availability" to "getAvailability" to fix the error
query = """
query GetAvailability($input: GetAvailabilityInputType!) {
  getAvailability(input: $input) {
    start_time
    end_time
  }
}
"""

print("Starting crawler...")
timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
outfile = f"Capacity_Report_{timestamp}.csv"

# Open file and write headers
f = open(outfile, mode='w', newline='')
writer = csv.writer(f)
writer.writerow(["Booking ID", "Date", "Type", "Status", "Slots", "Scraped At", "Notes"])

today = datetime.now()
days_to_scrape = 10

try:
    for type_name, s_id in services.items():
        print(f"Checking {type_name} (ID: {s_id})...")
        
        for i in range(days_to_scrape):
            # calculate date
            d = today + timedelta(days=i)
            date_str = d.strftime("%Y-%m-%d")
            
            # payload setup
            # FIXED: "start" and "end" didn't work, changed to start_date/end_date
            payload = {
                "query": query,
                "variables": {
                    "input": {
                        "company_id": comp_id, 
                        "location_id": loc_id,    
                        "service_id": s_id, 
                        "start_date": date_str,
                        "end_date": date_str
                    }
                }
            }
            
            # send request
            try:
                r = requests.post(url, headers=headers, json=payload)
                
                if r.status_code == 200:
                    resp_json = r.json()
                    
                    # check for errors in response
                    if "errors" in resp_json:
                        err = resp_json['errors'][0]['message']
                        print(f"  Error on {date_str}: {err}")
                        writer.writerow(["", date_str, type_name, "Error", 0, datetime.now(), err])
                        continue

                    data = resp_json.get("data", {})
                    slots = data.get("getAvailability", [])
                    
                    count = 0
                    if slots:
                        count = len(slots)
                    
                    status = "Available" if count > 0 else "Full/Closed"
                    
                    # fake booking id hash just to have a unique ID
                    b_id = abs(hash(f"{loc_id}-{date_str}-{type_name}")) if count > 0 else ""

                    if count > 0:
                        print(f"  {date_str}: Found {count} slots")
                    else:
                        print(f"  {date_str}: No slots")

                    writer.writerow([b_id, date_str, type_name, status, count, datetime.now().strftime("%Y-%m-%d"), ""])
                    
                else:
                    print(f"Failed to fetch {date_str}: {r.status_code}")
                    writer.writerow(["", date_str, type_name, "HTTP Error", 0, datetime.now(), r.status_code])

            except Exception as e:
                print(f"Crash on {date_str}: {e}")
            
            # sleep so we don't get blocked
            time.sleep(0.5)

finally:
    f.close()
    print(f"\nDone. Saved to {outfile}")