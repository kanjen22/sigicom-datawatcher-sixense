# -*- coding: utf-8 -*-
"""
Created on Sat Aug 28 11:33:21 2021

@author: zhangwei.ning
"""

from datetime import timedelta
import socket
from API_helpers import *
from API_Update_helper import *
import logging
from logging.handlers import TimedRotatingFileHandler
import os
import select

listening = True


def initialize_logger(log_dir):
    if not os.path.exists(log_dir):
        os.makedirs(log_dir)

    log_path = os.path.join(log_dir, "error_log.txt")
    # Set up TimedRotatingFileHandler to create a new file daily
    handler = TimedRotatingFileHandler(log_path, when="midnight", backupCount=10)
    handler.setLevel(logging.INFO)
    formatter = logging.Formatter(
        "\n%(asctime)s %(levelname)s: %(message)s", datefmt="%Y-%m-%d %H:%M:%S"
    )
    handler.setFormatter(formatter)

    logger = logging.getLogger()
    logger.setLevel(logging.INFO)
    logger.addHandler(handler)

    return logger


def dataWatcher(config, sensors_data: dict) -> None:
    # unpack config
    external_IP = config.external_IP
    port_No = config.port_No
    output_path = config.output_path
    sensor_IDs = config.sensor_IDs
    server_tz = config.server_tz
    include_freq = config.include_freq


    # Initialize logger
    log_dir = "./log_file"
    print(f"Find the output log files in folder: {log_dir}")
    logger = initialize_logger(log_dir)

    # log start of dataWatcher
    logger.info("\n#### Automatic dataWatcher function start ####")

    # register webhook URL with API
    try:
        uploadURL(external_IP, port_No, sensor_IDs)
    except Exception as e:
        logger.error(f"Failed to upload webhook URL: {e}", exc_info=True)
        print("Failed to register webhook URL. Check your IP and port settings.")
        return  # no point continuing if we can't register
    
    # set up socket
    HOST = ""
    s = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    s.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
    try:
        s.bind((HOST, int(port_No)))
    except OSError as e:
        logger.error(f"Failed to bind socket on port {port_No}: {e}", exc_info=True)
        print(f"Failed to bind socket on port {port_No}. Is the port already in use?")
        raise RuntimeError(f"Failed to bind socket on port {port_No}. Is the port already in use?") from e
    s.listen()

    # initialize last_t_dict — 2 hours ago in PST as starting point
    now = convert_datetime_timezone(datetime.now(), server_tz, "America/Los_Angeles")
    last_hourly_trigger = None
    last_t = now - timedelta(seconds=7200)
    last_t_dict = {sensor_ID: last_t for sensor_ID in sensor_IDs}

    print("DataWatcher running. Press Ctrl+C to stop and return to main menu.")

    try:
        while True:
            # select() waits up to 1 second, but acts immediately if connection is made
            readable, _, _ = select.select([s], [], [], 1)

            et = convert_datetime_timezone(
                datetime.now(), server_tz, "America/Los_Angeles"
            )
            ################################
            #### On-hour manual trigger ####
            ################################
            current_hour = et.replace(minute=0, second=0, microsecond=0)
            if et.minute == 10 and last_hourly_trigger != current_hour:
                last_hourly_trigger = current_hour
                print("\n#### On-hour manual trigger ####")
                for SN in sensor_IDs:
                    try:
                        # use the older of last_t and 1.5 hours ago
                        st = min(last_t_dict[SN], et - timedelta(seconds=4500))
                        ID_tz = sensors_data[SN].zone
                        log_msg = (
                            f"\nHourly trigger — sensor: {str(SN)}"
                            f"\nSearch start: {st.strftime("%Y-%m-%d %H:%M:%S")}."
                            f"\nSearch end: {et.strftime("%Y-%m-%d %H:%M:%S")}."
                        )
                        # get sensor timezone
                        if et - last_t_dict[SN] <= timedelta(minutes=10):
                            log_msg += "\n >>> skipped, data already received in past 10 minutes"
                            print(log_msg)
                            logger.info(log_msg)
                            continue

                        data = get_data(SN, ID_tz, st, et)
                        export_data(SN, ID_tz, data, last_t_dict, include_freq, output_path)

                        if data:
                            # convert last_t back to PST
                            last_t_ID_tz = datetime.strptime(data[-1]["datetime"], "%Y-%m-%d %H:%M:%S")
                            last_t_dict[SN] = convert_datetime_timezone(last_t_ID_tz, ID_tz, "America/Los_Angeles")
                            log_msg += f"\n >>> exported successfully with data to {output_path}"
                        else:
                            log_msg += f"\n >>> exported successfully with battery data only to {output_path}"
                        print(log_msg)
                        logger.info(log_msg)
                    except Exception as e:
                        # one sensor failed — log it and move to next sensor
                        logger.error(f"Hourly trigger failed for sensor {SN}: {e}", exc_info=True)
                        print(f"Error processing sensor {SN} — see log for details")

            ################################
            ### In-hour automatic trigger ##
            ################################
            if readable:
                try:
                    conn, addr = s.accept()
                    if addr[0] != "212.13.201.42":
                        # print(f"Ignored connection from unexpected IP: {addr[0]}")
                        conn.close()    # close connection to avoid resource leak
                        continue

                    with conn:  # only needs to open for recv
                        msg = conn.recv(1024)

                    data_dict = translate_data(msg)
                    if data_dict is None:
                        raise ValueError("translate_data returned None — message was not valid")
                    
                    if list(data_dict["data"]["data_types"].keys())[0] != "interval":
                        continue  # skip if not interval data silently

                    SN = str(data_dict["data"]["serial"])
                    if SN not in sensor_IDs:
                        print(f"Ignored message from sensor {SN} — not in sensor list")
                        continue

                    ID_tz = sensors_data[SN].zone
                    st = min(last_t_dict[SN], et - timedelta(seconds=4500))  # use the older of last_t and 1.5 hours ago
                    log_msg = (
                        f"\n#### In-hour automatic trigger ####\n"
                        f"Trigger json: {data_dict}\n"
                        f"Sensor: {str(SN)}\n"
                        f"Search start: {st.strftime("%Y-%m-%d %H:%M:%S")}.\n"
                        f"Search end: {et.strftime("%Y-%m-%d %H:%M:%S")}"
                    )
                    data = get_data(SN, ID_tz, st, et)
                    export_data(SN, ID_tz, data, last_t_dict, include_freq, output_path)
                    
                    if data:
                        # convert last_t back to PST
                        last_t_ID_tz = datetime.strptime(data[-1]["datetime"], "%Y-%m-%d %H:%M:%S")
                        last_t_dict[SN] = convert_datetime_timezone(last_t_ID_tz, ID_tz, "America/Los_Angeles")
                        log_msg += f"\n >>> exported successfully with data to {output_path}"
                    else:
                        log_msg += f"\n >>> exported with battery data only to {output_path}"

                    print(log_msg)
                    logger.info(log_msg)
                        
                except Exception as e:
                    # one connection failed — log it and keep the loop alive
                    logger.error(f"Error handling incoming connection: {e}", exc_info=True)
                    print("Error handling connection — see log for details")

    except KeyboardInterrupt:
        print("\nDataWatcher stopped. Returning to main menu...")
    finally:
        s.close()
        logger.info("\n#### Automatic dataWatcher function stopped. Socket closed cleanly. ####")
