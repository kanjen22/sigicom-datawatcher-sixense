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

    while True:

        # ------- main menu --------
        main_menu = {
            "0": "Look up sensors (please enter project #)",
            "1": "Look up projects (please enter sensor #)",
            "2": "Automatic data downloading",
            "3": "Plot and export historical data",
        }
        print("========== Main Menu ===========")
        for key in main_menu.keys():
            print(f"%s\t\t%s" % (key, main_menu[key]))
        item = input("Select item: ")

        if item not in main_menu:
            print("Provide a valid option!\n")

        # Look up sensors
        elif item == "0":
            listProjects(projects_data)
            while True:
                project_ID = input("Please enter the project No.: ")
                if project_ID in projects_data:
                    p = projects_data[project_ID]
                    break
                print("Please provide a valid project No.")
            print("--------------------------------------")
            print("Project Name: %s\nProject ID: %s" % (p.name, p.id))
            print(
                "Project sensors: \n"
                + "\n".join([i + " / " + p.sensors[i].name for i in p.sensors.keys()])
            )
            print("--------------------------------------")

        # Look up projects
        elif item == "1":
            listSensors(sensors_data)
            flag = True
            while True:
                sensor_ID = input("Please enter the sensor No.: ")
                if sensor_ID in sensors_data:
                    s = sensors_data[sensor_ID]
                    break
                print("Please provide a valid sensor No.")
            print("--------------------------------------")
            print("Sensor Name: %s\nSensor ID: %s" % (s.name, s.id))
            print(
                "Sensor projects: \n"
                + "\n".join([i + " / " + s.projects[i].name for i in s.projects.keys()])
            )
            print("--------------------------------------")

        # Sigicom DataWatcher Tool (with .txt)
        elif item == "2":
            while True:
                try:
                    (
                        external_IP,
                        port_No,
                        output_path,
                        sensor_IDs,
                        server_tz,
                        include_freq,
                    ) = read_serial(pathToDir + file_name)
                    # Check if all sensor IDs are valid
                    if all(sensor_id in sensors_data for sensor_id in sensor_IDs):
                        print(f'Your external_IP: "{external_IP}"')
                        print(f'port No.: "{port_No}"')
                        print(f'server timezone: "{server_tz}"')
                        re_enter = input(
                            "Enter [r/R] to reload IP, port, servertimezone AFTER txt fix, [q/Q] to give up, or enter to continue: "
                        )
                        if re_enter.lower() == "r":
                            continue
                        elif re_enter.lower() == "q":
                            break
                        elif re_enter == "":
                            dataWatcher(
                                external_IP,
                                port_No,
                                output_path,
                                sensor_IDs,
                                sensors_data,
                                server_tz,
                                include_freq,
                            )
                            break
                        else:
                            print("Please provide a valid option")
                    else:
                        invalid_sensor_ids = [
                            sensor_id
                            for sensor_id in sensor_IDs
                            if sensor_id not in sensors_data
                        ]
                        re_enter = input(
                            f'Invalid sensor No(s) {", ".join(invalid_sensor_ids)} in txt file, '
                            "please hit enter AFTER txt fix."
                        )
                except Exception as e:
                    print(e)
                    continue

        elif item == "3":
            while True:
                option = input("Hit enter to continue or [q/Q] to quit: ")
                if option.lower() == "q":
                    break
                elif option == "":
                    # User input sensor IDs
                    while True:
                        sensor_IDs = (
                            input("Please select sensors" ' No.: (separated by ",")')
                            .replace(" ", "")
                            .split(",")
                        )
                        invalid_sensor_ids = [
                            sensor_id
                            for sensor_id in sensor_IDs
                            if sensor_id not in sensors_data
                        ]
                        if any(invalid_sensor_ids):
                            print(
                                f'Invalid sensor No(s) {", ".join(invalid_sensor_ids)}, please re-enter sensors No.'
                            )
                        else:
                            break

                    # User input start and end time
                    while True:
                        try:
                            start_time = datetime.strptime(
                                input("Enter the start time (yyyy-mm-dd hh:mm): "),
                                "%Y-%m-%d %H:%M",
                            )
                            end_time = datetime.strptime(
                                input("Enter the end time (yyyy-mm-dd hh:mm): "),
                                "%Y-%m-%d %H:%M",
                            )
                            if start_time > end_time:
                                print(
                                    "Error: Start time cannot be later than end time."
                                )
                            else:
                                break
                        except ValueError:
                            print(
                                "Error: Invalid datetime format. Please provide the datetime in the format 'yyyy-mm-dd hh:mm'."
                            )

                    # get output_path
                    _, _, output_path, _, _, include_freq = read_serial(
                        pathToDir + file_name
                    )
                    # Confirm input
                    print("Sensors list:\n%s" % "\n".join(sensor_IDs))
                    print("Start time:", start_time)
                    print("End time:", end_time)
                    print("Output path:", output_path)

                    re_enter = input(
                        "Hit [r/R] to re-enter the provided info, or enter to continue: "
                    )
                    if re_enter.lower() == "r":
                        continue
                    elif re_enter == "":
                        try:
                            # Plot data for each sensor
                            for ID in sensor_IDs:
                                ID_tz = sensors_data[ID].zone
                                # plot and get data (already converted back to ID_tz)
                                data = plotting(
                                    ID,
                                    ID_tz,
                                    # convert it to PST then search (INFRANET is in PST)
                                    convert_datetime_timezone(
                                        start_time, ID_tz, "America/Los_Angeles"
                                    ),
                                    convert_datetime_timezone(
                                        end_time, ID_tz, "America/Los_Angeles"
                                    ),
                                )
                                export_hist = True
                                while export_hist:
                                    exp = input(
                                        "Do you want to export historical data [y/n]? :"
                                    )
                                    if exp.lower() not in ["y", "n"]:
                                        print("Please provide a valid input.")
                                        continue
                                    elif exp.lower() == "y":
                                        export_data(
                                            ID, sensors_data[ID].zone, data, {}, include_freq, output_path
                                        )
                                    export_hist = False

                            break
                        except Exception as e:
                            print(e)
                            continue
                    else:
                        print("Please provide a valid option")
                else:
                    print("Please provide a valid option")
