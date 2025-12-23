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

listening = True

# ---------- log in credential ------------
user = "user"
token = "7569:54e8b0f9c2156fcd9e764e4511d7e267df79c37f76e26b06a643eed324f7864b"
header = {"Accept": "application/json", "Content-Type": "application/json"}


def initialize_logger(log_dir):
    if not os.path.exists(log_dir):
        os.makedirs(log_dir)

    log_path = os.path.join(log_dir, "error_log.txt")
    # Set up TimedRotatingFileHandler to create a new file daily
    handler = TimedRotatingFileHandler(log_path, when="midnight", backupCount=10)
    handler.setLevel(logging.ERROR)
    formatter = logging.Formatter(
        "%(asctime)s %(levelname)s: %(message)s", datefmt="%Y-%m-%d %H:%M:%S"
    )
    handler.setFormatter(formatter)

    logger = logging.getLogger()
    logger.setLevel(logging.ERROR)
    logger.addHandler(handler)

    return logger


def dataWatcher(
    external_IP, port_No, output_path, sensor_IDs, sensors_data, server_tz, include_freq
) -> None:
    # Initialize logger
    log_dir = "./log_file"
    print(f"Find the output log files in folder: {log_dir}")
    logger = initialize_logger(log_dir)

    # update url to API server
    uploadURL(external_IP, port_No, sensor_IDs)

    # connect to the port listening to API
    HOST = ""
    s = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    s.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
    s.bind((HOST, int(port_No)))
    print("Waiting for connection...")
    s.setblocking(False)  # Set the socket to non-blocking

    now = convert_datetime_timezone(datetime.now(), server_tz, "America/Los_Angeles")
    last_t = now - timedelta(0, 7200)
    last_t_dict = {sensor_ID: last_t for sensor_ID in sensor_IDs}

    while listening:
        try:
            et = convert_datetime_timezone(
                datetime.now(), server_tz, "America/Los_Angeles"
            )
            ################################
            #### On-hour manual trigger ####
            ################################
            if et.minute == 10 and et.second == 0:
                for SN in sensor_IDs:
                    # use the older of last_t and 1.5 hours ago
                    st = min(last_t_dict[SN], et - timedelta(0, 4500))
                    log_msg = (
                        f"\n#### On-hour manual trigger ####"
                        f"\nManual Hourly Search sensor: {str(SN)}"
                        f"\nSearch start time is: {st.strftime("%Y-%m-%d %H:%M:%S")}."
                        f"\nSearch end time is: {et.strftime("%Y-%m-%d %H:%M:%S")}."
                    )
                    # get sensor timezone
                    ID_tz = sensors_data[SN].zone
                    if et - last_t_dict[SN] > timedelta(minutes=10):
                        data = get_data(SN, ID_tz, st, et)
                        success = export_data(
                            SN, ID_tz, data, last_t_dict, include_freq, output_path
                        )
                        if success:
                            if data:
                                # convert last_t back to PST
                                last_t_ID_tz = datetime.strptime(
                                    data[-1]["datetime"], "%Y-%m-%d %H:%M:%S"
                                )
                                last_t_PST = convert_datetime_timezone(
                                    last_t_ID_tz, ID_tz, "America/Los_Angeles"
                                )
                                last_t_dict[SN] = last_t_PST
                                log_msg += "--> datafile successfully exported with reading data.\n"
                            else:
                                log_msg += "--> datafile successfully exported with ONLY battery data..\n"
                        else:
                            print('"data" content is: ', data)
                            log_msg += "--> datafile export failed.\n"
                    else:
                        log_msg += "--> skip since sensor already has data in past 10 minutes.\n"

                    # print and write log
                    print(log_msg)
                    logger.error(log_msg)

                print("Waiting for connection...")
                # Sleep for a short while to ensure that the operations for this minute are not repeated
                time.sleep(1)

            ################################
            ### In-hour automatic trigger ##
            ################################
            s.listen()
            conn, addr = s.accept()  # continue accepting and checking connection
            if addr[0] == "212.13.201.42":
                print(f"Connection established for sensor lists from {addr[0]}")
                with conn:
                    print(f"Connected at {et.strftime("%Y-%m-%d %H:%M:%S")} by", addr)
                    msg = conn.recv(1024)
                    data_dict = trans_data(msg)
                    if list(data_dict["data"]["data_types"].keys())[0] == "interval":
                        SN = str(data_dict["data"]["serial"])
                        # skip sensors that are not in the sensor_IDs list
                        if SN in sensor_IDs:
                            # get sensor timezone
                            ID_tz = sensors_data[SN].zone
                            # use the older of last_t and 1.5 hours ago
                            st = min(last_t_dict[SN], et - timedelta(0, 4500))
                            log_msg = (
                                f"\n#### In-hour automatic trigger ####\n"
                                f"Trigger json: {data_dict}\n"
                                f"Search sensor: {str(SN)}\n"
                                f"Search start time is: {st.strftime("%Y-%m-%d %H:%M:%S")}.\n"
                                f"Search end time is: {et.strftime("%Y-%m-%d %H:%M:%S")}.\n"
                            )
                            data = get_data(SN, ID_tz, st, et)
                            success = export_data(
                                SN, ID_tz, data, last_t_dict, include_freq, output_path
                            )
                            if success:
                                # convert last_t back to PST
                                last_t_ID_tz = datetime.strptime(
                                    data[-1]["datetime"], "%Y-%m-%d %H:%M:%S"
                                )
                                last_t_PST = convert_datetime_timezone(
                                    last_t_ID_tz, ID_tz, "America/Los_Angeles"
                                )
                                last_t_dict[SN] = last_t_PST
                                log_msg += "--> datafile successfully exported.\n"
                            else:
                                print('"data" content is: ', data)
                                log_msg += "--> datafile export failed.\n"

                            # print and write log
                            print(log_msg)
                            logger.error(log_msg)
                            
                print("Waiting for connection...")

        except Exception as e:
            if not isinstance(e, BlockingIOError):
                print(e)
                logger.error(e)
            continue
