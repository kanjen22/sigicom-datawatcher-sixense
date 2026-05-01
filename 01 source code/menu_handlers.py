from datetime import datetime

from api_client import get_data
from config import SERVER_TZ
from exporter import export_data
from utils import (
    listProjects,
    listSensors,
    plotting,
)
from read_serial import read_serial
from DataWatcher_helper import dataWatcher

# get logger
import logging
logger = logging.getLogger("datawatcher")


def handle_lookup_sensors(projects_data) -> None:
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


def handle_lookup_projects(sensors_data) -> None:
    listSensors(sensors_data)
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


def handle_auto_download(sensors_data, pathToDir, file_name) -> None:
    while True:
        try:
            config = read_serial(pathToDir + file_name)
        except Exception as e:
            logger.error(f"Failed to read serial.txt: {e}", exc_info=True)
            print(f"Error reading serial.txt: {e}. Please fix serial.txt and retry.")
            input("Fix serial.txt then hit enter to retry, or Ctrl+C to quit.")
            continue

        # Check if all sensor IDs are valid
        invalid_sensor_ids = [
            sid for sid in config.sensor_IDs if sid not in sensors_data
        ]
        if invalid_sensor_ids:
            input(
                f'Invalid sensor No(s) {", ".join(invalid_sensor_ids)} in txt file, '
                "please hit 'ENTER' AFTER txt fix."
            )
            continue

        print(f'Your external_IP: "{config.ip_address}"')
        print(f'Port No.: "{config.port_no}"')
        print(f'Server timezone: "{SERVER_TZ}"')
        re_enter = input(
            "Enter [r/R] to reload IP, port, server timezone AFTER re-configuring serial.txt,\n"
            "Enter [q/Q] to give up,\n"
            "or hit 'ENTER' to continue: "
        )
        if re_enter.lower() == "r":
            continue
        elif re_enter.lower() == "q":
            break
        elif re_enter == "":
            dataWatcher(config, sensors_data)
            break
        else:
            print("Please provide a valid option")


def handle_historical_download(sensors_data, pathToDir, file_name) -> None:
    while True:
        option = input("Hit 'ENTER' to continue or [q/Q] to quit: ")
        if option.lower() == "q":
            break
        elif option != "":
            print("Please provide a valid option")
            continue

        # select sensors' IDs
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
            if invalid_sensor_ids:
                print(
                    f'Invalid sensor No(s) {", ".join(invalid_sensor_ids)}, please re-enter sensors No.'
                )
            else:
                break

        # select time range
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
        try:
            config = read_serial(pathToDir + file_name)
        except Exception as e:
            logger.error(f"Failed to read serial.txt: {e}", exc_info=True)
            print(f"Error reading serial.txt: {e}")
            break

        # Confirm input
        print(f"""
            Sensors list:\n{'\n'.join(sensor_IDs)}
            \nStart time: {start_time}
            \nEnd time: {end_time}
            \nOutput path: {config.output_path}
            """
        )

        re_enter = input(
            "Hit [r/R] to re-enter the provided info, or hit 'ENTER' to continue: "
        )
        if re_enter.lower() == "r":
            continue
        elif re_enter != "":
            print("Please provide a valid option")
            continue

        # fetch, plot, export
        try:
            # Plot data for each sensor
            for ID in sensor_IDs:
                ID_tz = sensors_data[ID].zone
                data_rows = get_data(ID, ID_tz, start_time, end_time, Type="intervals")
                plotting(ID, data_rows, start_time, end_time)
                while True:
                    exp = input("Do you want to export historical data [y/n]? :")
                    if exp.lower() == "y":
                        export_data(
                            ID, sensors_data[ID].zone, data_rows, {}, config.include_freq, config.output_path
                        )
                        break
                    elif exp.lower() == "n":
                        break
                    else:
                        print("Please provide a valid input.")
                logger.info(f"Historical data download successful for sensor {ID} with time range {start_time} to {end_time}")
            break
        except Exception as e:
            logger.error(f"Error in handle_historical_download: {e}", exc_info=True)
            print(f"Error: {e} — see log for details")
            continue
