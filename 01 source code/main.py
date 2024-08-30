# -*- coding: utf-8 -*-
"""
Created on Thurs Nov 28 18:58:00 2023

@author: kanjen.liu
"""
from DataWatcher_helper import *
from project_class import Project
from read_serial import *
from sensor_class import Sensor
from API_helpers import *
from datetime import datetime

from plot import *


class ContinueI(Exception):
    pass


# ---------- log in credential ------------
user = "user"
token = "7569:54e8b0f9c2156fcd9e764e4511d7e267df79c37f76e26b06a643eed324f7864b"
header = {"Accept": "application/json", "Content-Type": "application/json"}
pathToDir = "./" + "\\"  # os.path.dirname(os.path.abspath(__file__)) + '\\'
file_name = "serial.txt"

if __name__ == "__main__":

    # ---------- build project and sensor structure ------------
    print("... extracting data ...")
    """
    projects_data = {
        '719020': sensor object
        ...
    }
    sensors_data = {
        '109307': project object
        ...
    }
    """
    projects_data, sensors_data = {}, {}
    projects = requests.get(
        f"https://soldataus.infralogin.com/api/v1/project",
        headers=header,
        auth=(user, token),
    )
    projects = projects.json()
    for project in projects:
        if project["name"] == "test":
            continue
        # project
        project_id, project_name, project_timezone = (
            str(project["project_id"]),
            project["name"],
            project["timezone"],
        )
        if project_id not in projects_data:  # create project object
            projects_data[project_id] = Project(
                project_name, project_id, project_timezone
            )
        # sensor
        mps = requests.get(
            f'https://soldataus.infralogin.com{project["measure_point_url"]}',
            headers=header,
            auth=(user, token),
        )
        mps = mps.json()
        for mp in mps:
            sensor_id, sensor_name, sensor_type, sensor_timezone = (
                str(mp["sensors"][0]["sensor_serial"]),
                mp["name"],
                mp["sensor_type"],
                project_timezone,
            )
            # store sensor_data
            if sensor_id not in sensors_data:
                sensors_data[sensor_id] = Sensor(
                    sensor_name, sensor_id, sensor_timezone
                )
            # connect sensor and project
            projects_data[project_id].add_sensor(sensors_data[sensor_id])
            sensors_data[sensor_id].add_project(projects_data[project_id])

    # -------- Sigicom Tool --------
    print("--------- Welcome to Sigicom DataWatcher Tool -----------")

    # ------- list call projects --------
    listProjects(projects_data)

    ID = "109307"
    start_time = datetime.strptime("2024-05-02 12:11", "%Y-%m-%d %H:%M")
    end_time = datetime.strptime("2024-05-02 20:00", "%Y-%m-%d %H:%M")

    try:
        # if is on east coats -> has to minus 3 hours then search
        ID_tz = sensors_data[ID].zone
        start_time = convert_datetime_timezone(start_time, ID_tz, "America/Los_Angeles")
        end_time = convert_datetime_timezone(end_time, ID_tz, "America/Los_Angeles")
        inD = data_to_plot(ID, ID_tz, start_time, end_time)
        plotting(ID, inD, start_time, end_time)

    except Exception as e:
        print(e)
