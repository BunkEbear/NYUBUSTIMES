import json
import os
import re
import time
from datetime import datetime, timezone

from classAPIO import stop

CONFIG_FILE = "config/nyu_stops.json"   # input: which stops are enabled
OUTPUT_DIR = "output"                   # output: one json per stop
POLL_SECONDS = 60


# GET STOPS
def get_selected_stops(filename=CONFIG_FILE):
    # get stops marked as true from the stop list json
    with open(filename, "r", encoding="utf-8") as file:
        stop_data = json.load(file)

    return [name for name, enabled in stop_data.items() if enabled is True]


def stop_to_dict(stopObject):
    routes = []
    for routeObject in stopObject.routes:
        times = sorted(t for t in routeObject.busTimes if t is not None)
        routes.append({
            "name": routeObject.name,
            "colorHexCode": routeObject.colorHexCode,
            "busTimes": [round(t, 1) for t in times],
        })
    return {"routes": routes}


def stop_path(name, directory=OUTPUT_DIR):
    # file name is the stop name; only strip characters that are illegal in file names
    safe_name = re.sub(r'[<>:"/\\|?*]', "_", name).strip()
    return os.path.join(directory, f"{safe_name}.json")


def write_json(output, path):
    # temp file + swap, so readers never see a half-written file
    os.makedirs(os.path.dirname(path), exist_ok=True)
    tmp_path = path + ".tmp"
    with open(tmp_path, "w", encoding="utf-8") as f:
        json.dump(output, f, indent=2)
    os.replace(tmp_path, path)


stopObjectDict = {}   # stop name -> stop object

try:
    while True:
        print("UPDATING JSON")

        # 1. read the config every cycle, so toggling a stop takes effect without a restart
        selectedNames = get_selected_stops()

        # 2. build stop objects for newly enabled stops (the slow part, done once per stop)
        for name in selectedNames:
            if name not in stopObjectDict:
                try:
                    stopObjectDict[name] = stop(name)
                except Exception as e:
                    print(f"Could not create stop {name!r}: {e}")

        # 3. drop stop objects that were disabled in the config, and delete their json
        for name in list(stopObjectDict):
            if name not in selectedNames:
                del stopObjectDict[name]
                try:
                    os.remove(stop_path(name))
                except FileNotFoundError:
                    pass

        # 4. refresh buses for each stop and write its own json
        updated = datetime.now(timezone.utc).isoformat()

        for name, stopObject in stopObjectDict.items():
            try:
                stopObject.getBusses()
            except Exception as e:
                print(f"Update failed for {name}: {e}")
                continue

            output = {"updated": updated, **stop_to_dict(stopObject)}
            write_json(output, stop_path(name))

        time.sleep(POLL_SECONDS)

except KeyboardInterrupt:
    print("Stopped.")