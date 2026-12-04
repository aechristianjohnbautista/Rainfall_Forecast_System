
import requests
import csv
import os
from datetime import datetime, date
from zoneinfo import ZoneInfo

# ==================================================
# 1. WEATHER STATION CONFIGURATION
# ==================================================

STATIONS = {
    "AWS-01": {
        "latitude": 16.32,
        "longitude": 121.06
    },
    "AWS-02": {
        "latitude": 16.28,
        "longitude": 121.04
    },
    "AWS-03": {
        "latitude": 16.31,
        "longitude": 121.07
    }
}

TIMEZONE = "Asia/Manila"

# ==================================================
# 2. OPEN-METEO API CONFIGURATION
# ==================================================

API_URL = "https://api.open-meteo.com/v1/forecast"

# ==================================================
# 3. DATE AND WEEKLY CSV CONFIGURATION
# ==================================================

now = datetime.now(ZoneInfo(TIMEZONE))
today = now.date()

download_time = now.strftime("%Y-%m-%d %H:%M:%S")

year, week, _ = today.isocalendar()

# Repository data folder
BASE_FOLDER = os.path.dirname(os.path.abspath(__file__))
DATA_FOLDER = os.path.join(BASE_FOLDER, "data")

os.makedirs(DATA_FOLDER, exist_ok=True)

# One CSV file per ISO week
filename = os.path.join(
    DATA_FOLDER,
    f"rainfall_forecast_{year}_week_{week:02d}.csv"
)

print("===================================")
print("WEEKLY RAINFALL FORECAST DOWNLOADER")
print("===================================")
print("Download time:", download_time)
print("ISO week:", week)
print("Output file:", filename)

# ==================================================
# 4. DOWNLOAD FORECAST FOR EACH STATION
# ==================================================

records = []

for station_id, coordinates in STATIONS.items():

    print("\nDownloading:", station_id)

    params = {
        "latitude": coordinates["latitude"],
        "longitude": coordinates["longitude"],
        "daily": [
            "rain_sum",
            "precipitation_sum",
            "precipitation_probability_max"
        ],
        "forecast_days": 4,
        "timezone": TIMEZONE,
        "precipitation_unit": "mm"
    }

    try:

        response = requests.get(
            API_URL,
            params=params,
            timeout=30
        )

        response.raise_for_status()

        data = response.json()
        daily = data["daily"]

        count = 0

        for i, forecast_date in enumerate(daily["time"]):

            forecast_day = date.fromisoformat(forecast_date)

            # Exclude today; obtain the next 3 days
            if forecast_day > today and count < 3:

                rainfall = daily["rain_sum"][i]
                precipitation = daily["precipitation_sum"][i]
                probability = daily[
                    "precipitation_probability_max"
                ][i]

                records.append([
                    download_time,
                    station_id,
                    coordinates["latitude"],
                    coordinates["longitude"],
                    forecast_date,
                    rainfall,
                    precipitation,
                    probability
                ])

                print(
                    f"{forecast_date} | "
                    f"Rain: {rainfall} mm | "
                    f"Precipitation: {precipitation} mm | "
                    f"Probability: {probability}%"
                )

                count += 1

        if count != 3:
            print(
                f"WARNING: Only {count} forecast days "
                f"received for {station_id}"
            )
        else:
            print(f"{station_id}: Download successful!")

    except requests.exceptions.RequestException as error:
        print(f"API connection error for {station_id}: {error}")

    except (KeyError, TypeError, ValueError) as error:
        print(f"Data processing error for {station_id}: {error}")

# ==================================================
# 5. SAVE DATA TO WEEKLY CSV
# ==================================================

if records:

    file_has_data = (
        os.path.exists(filename)
        and os.path.getsize(filename) > 0
    )

    # Append records to the current week's CSV
    with open(
        filename,
        "a",
        newline="",
        encoding="utf-8"
    ) as file:

        writer = csv.writer(file)

        if not file_has_data:
            writer.writerow([
                "Download_Date",
                "Station_ID",
                "Latitude",
                "Longitude",
                "Forecast_Date",
                "Rainfall_mm",
                "Precipitation_mm",
                "Rain_Probability_percent"
            ])

        writer.writerows(records)

    print("\n===================================")
    print("FORECAST DOWNLOAD COMPLETED")
    print("===================================")
    print("Total records:", len(records))
    print("Weekly CSV database:", filename)

else:
    raise RuntimeError(
        "No forecast records downloaded. "
        "Check API connection and station responses."
    )
