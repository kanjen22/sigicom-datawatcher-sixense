# -*- coding: utf-8 -*-
"""
Created on Thurs Nov 28 18:58:00 2023
@author: kanjen.liu
"""
from api_client import build_projects_sensors_data
from menu_handlers import (
    handle_lookup_sensors,
    handle_lookup_projects,
    handle_auto_download,
    handle_historical_download,
)
from utils import listProjects
from logger import setup_logger

pathToDir = "./" + "\\"
file_name = "serial.txt"

if __name__ == "__main__":
    # initialize logger
    logger_name = "datawatcher"
    logger = setup_logger(logger_name)
    logger.info("DataWatcher starting up")

    print("... extracting data ...")
    """
        projects_data = {'719020': sensor object ...}
        sensors_data = {'109307': project object ...}
    """
    try:
        projects_data, sensors_data = build_projects_sensors_data()
    except Exception as e:
        logger.error(f"Failed to build project/sensor data: {e}", exc_info=True)
        raise SystemExit("Startup failed — check log for details")

    print("--------- Welcome to Sigicom DataWatcher Tool -----------")
    listProjects(projects_data)

    MENU = {
        "0": "Look up sensors (please enter project #)",
        "1": "Look up projects (please enter sensor #)",
        "2": "Automatic data downloading",
        "3": "Plot and export historical data",
    }

    HANDLERS = {
        "0": lambda: handle_lookup_sensors(projects_data),
        "1": lambda: handle_lookup_projects(sensors_data),
        "2": lambda: handle_auto_download(sensors_data, pathToDir, file_name),
        "3": lambda: handle_historical_download(sensors_data, pathToDir, file_name),
    }

    while True:
        print("\n========== Main Menu ===========")
        for key, desc in MENU.items():
            print(f"{key}\t\t{desc}")
        item = input("Select item: ")

        if item not in HANDLERS:
            print("Provide a valid option!\n")
            continue

        HANDLERS[item]()
