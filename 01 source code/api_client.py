import requests
import json
import time
from datetime import datetime
import pandas as pd

from config import USER, TOKEN, HEADER
from utils import convert_datetime_timezone, json_to_list
from models import Sensor, Project

# get logger
import logging
logger = logging.getLogger("datawatcher")

def build_projects_sensors_data() -> tuple[dict, dict]:
    projects_data, sensors_data = {}, {}
    projects = requests.get(
        "https://soldataus.infralogin.com/api/v1/project",
        headers=HEADER,
        auth=(USER, TOKEN),
    )
    projects = projects.json()
    for project in projects:
        if project["name"] == "test":
            continue
        project_id = str(project["project_id"])
        project_name = project["name"]
        project_timezone = project["timezone"]
        if project_id not in projects_data:
            projects_data[project_id] = Project(project_name, project_id, project_timezone)
        mps = requests.get(
            f'https://soldataus.infralogin.com{project["measure_point_url"]}',
            headers=HEADER,
            auth=(USER, TOKEN),
        )
        mps = mps.json()
        for mp in mps:
            sensor_id = str(mp["sensors"][0]["sensor_serial"])
            sensor_name = mp["name"]
            sensor_timezone = project_timezone
            if sensor_id not in sensors_data:
                sensors_data[sensor_id] = Sensor(sensor_name, sensor_id, sensor_timezone)
            projects_data[project_id].add_sensor(sensors_data[sensor_id])
            sensors_data[sensor_id].add_project(projects_data[project_id])
    return projects_data, sensors_data


def generate_search_url(SN, start_time, end_time, aggregator=False):
    """
    Return search_url with SN, start_time, and end_time

    SN: serial number, str
    start_time: datetime object
    end_time: datetime object
    aggregator: whether to aggregate data, bool
    """
    data = {
        "datetime_from": start_time.strftime("%Y-%m-%d %H:%M"),
        "datetime_to": end_time.strftime("%Y-%m-%d %H:%M"),
        "aggregator": 1 if not aggregator else 0,
    }
    # convert all keys values to string type
    data = json.dumps(data, default=str)
    response = requests.post(
        "https://soldataus.infralogin.com/api/v1/sensor/{}/search".format(SN),
        data=data,
        headers=HEADER,
        auth=(USER, TOKEN),
    )
    if response.status_code == 200:
        search_url = response.json()["self_url"]
    else:
        logger.warning(f"generate_search_url: API returned status {response.status_code} for sensor {SN}")
        return None
    return search_url


def check_search_state(search_url):
    response = requests.get(
        "https://soldataus.infralogin.com" + search_url,
        headers=HEADER,
        auth=(USER, TOKEN),
    )
    state = response.json()["state"]
    return state


def search_data(search_url):
    res = requests.get(
        f"https://soldataus.infralogin.com{search_url}/data",
        headers=HEADER,
        auth=(USER, TOKEN),
    )
    data = res.json()
    return data


def get_data(SN, ID_tz, sdt_ID_tz, edt_ID_tz, Type="intervals", aggregator=False):
    """
    return requested data of the given time frame in ID_tz

    SN: serial number, str
    sdt_ID_tz: start datetime, datetime object (in ID_tz)
    edt_ID_tz: end datetime, datetime object (in ID_tz)
    Type: data type, str

    return data: list of dict, with keys "datetime"(in ID_tz), "value"/"max", "label", and optionally "frequency"
    """
    try:
        # convert sdt and edt from ID_tz to PST for API search (INFRANET is in PST)
        sdt_PST = convert_datetime_timezone(sdt_ID_tz, ID_tz, "America/Los_Angeles")
        edt_PST = convert_datetime_timezone(edt_ID_tz, ID_tz, "America/Los_Angeles")
        search_url = generate_search_url(SN, sdt_PST, edt_PST, aggregator=aggregator)

        if not search_url:
            raise ValueError(f"get_data: no valid search URL returned for sensor {SN}. Check time range.")
        
        for _ in range(100):
            state = check_search_state(search_url)
            if state in ["finished", "abort"]:
                break
            time.sleep(3)
        else:
            # for/else in Python: the else block runs if the loop never hit break
            raise TimeoutError(f"get_data: search never completed for sensor {SN} after 100 attempts")

        value = search_data(search_url)
        data = json_to_list(value, Type)

        # convert ts from PST to ID_tz
        for i, item in enumerate(data):
            item["datetime"] = convert_datetime_timezone(
                datetime.strptime(item["datetime"], "%Y-%m-%d %H:%M:%S"),
                "America/Los_Angeles",
                ID_tz,
            ).strftime("%Y-%m-%d %H:%M:%S")
            data[i]["datetime"] = item["datetime"]
        return data

    except (ValueError, TimeoutError):
        raise  # already descriptive, just re-raise as-is
    except requests.exceptions.Timeout as e:
        raise RuntimeError(f"get_data: API request timed out for sensor {SN}") from e
    except requests.exceptions.RequestException as e:
        raise RuntimeError(f"get_data: API request failed for sensor {SN}: {e}") from e
    except Exception as e:
        raise RuntimeError(f"get_data: unexpected error for sensor {SN}: {e}") from e
    

def get_battv(sn):
    '''
    return batt_v_time, batt_v, batt_l_time, batt_level in
    '''
    res = requests.get(
        f"https://soldataus.infralogin.com/api/v1/device/C22/{sn}/status",
        headers=HEADER,
        auth=(USER, TOKEN),
    )
    sensor = res.json()
    batt_v_time, batt_v, batt_l_time, batt_level = None, None, None, None
    if sensor["battery_voltage"]:
        # Extract all (timestamp, voltage) pairs
        battery_readings = [
            list(entry.items())[-1] for entry in sensor["battery_voltage"]
        ]
        # Find the latest reading by timestamp
        batt_v_time, batt_voltage = max(
            battery_readings, key=lambda x: int(x[0])
        )
        # Format final outputs
        batt_v_time = pd.to_datetime(int(batt_v_time), unit='s', utc=True)   # converts to utc
        batt_v = round(batt_voltage, 2)
    if sensor["battery_level"]:
        batt_l_time, batt_level = list(sensor["battery_level"][0].items())[-1]
        batt_l_time = pd.to_datetime(int(batt_l_time), unit='s', utc=True)   # convert to utc

    return batt_v_time, batt_v, batt_l_time, batt_level


def upload_url(external_IP, port_No, sensor_IDs) -> None:
    for sensor_ID in sensor_IDs:
        project_url = f'http://{external_IP}:{port_No}'
        url = project_url
        para_I = {'data_types': {'transient': True, 'interval': True}, 'url': url}
        para_I = json.dumps(para_I)
        res = requests.post(
            f'https://soldataus.infralogin.com/api/v1/sensor/{sensor_ID}/data_watcher',
            headers=HEADER,
            data=para_I,
            auth=(USER, TOKEN)
            )
        if res.status_code == 204:
            logger.info(f"Webhook URL uploaded successfully for sensor {sensor_ID}")
        else:
            raise RuntimeError(f"upload_url failed for sensor {sensor_ID}: status {res.status_code}")