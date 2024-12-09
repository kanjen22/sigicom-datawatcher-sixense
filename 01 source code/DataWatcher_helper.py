# -*- coding: utf-8 -*-
"""
Created on Sat Aug 28 11:33:21 2021

@author: zhangwei.ning
"""

from datetime import timedelta
import socket
from API_helpers import *
from API_Update_helper import *

listening = True

# ---------- log in credential ------------
user = "user"
token = "7569:54e8b0f9c2156fcd9e764e4511d7e267df79c37f76e26b06a643eed324f7864b"
header = {"Accept": "application/json", "Content-Type": "application/json"}


def dataWatcher(external_IP, port_No, output_path, sensor_IDs, sensors_data, server_tz) -> None:
    # update url to API server
    uploadURL(external_IP, port_No, sensor_IDs)

    # connect to the port listening to API
    HOST = ""
    s = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    s.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
    s.bind((HOST, int(port_No)))
    print("Waiting for connection...")
    s.setblocking(False)  # Set the socket to non-blocking

    now = convert_datetime_timezone(datetime.now(), server_tz, 'America/Los_Angeles')
    last_t = now - timedelta(0, 7200)
    last_t_dict = {sensor_ID: last_t for sensor_ID in sensor_IDs}

    while listening:
        try:
            et = convert_datetime_timezone(datetime.now(), server_tz, 'America/Los_Angeles')
            st = et - timedelta(0, 4500)
            st_str, et_str = st.strftime("%Y-%m-%d %H:%M:%S"), et.strftime(
                "%Y-%m-%d %H:%M:%S"
            )
            ################################
            #### On-hour manual trigger ####
            ################################
            if et.minute == 10 and et.second == 0:
                for SN in sensor_IDs:
                    # get sensor timezone
                    ID_tz = sensors_data[SN].zone
                    if et - last_t_dict[SN] > timedelta(minutes=10):
                        print("Manual Hourly Search sensor: " + str(SN))
                        print(f"Search start time is: {st_str}.")
                        print(f"Search end time is: {et_str}.")
                        data = get_data(SN, ID_tz, st, et)
                        export_data(SN, ID_tz, data, last_t_dict, output_path)
                        if data:
                            # convert last_t back to PST
                            last_t_ID_tz = datetime.strptime(
                                data[-1]["datetime"], "%Y-%m-%d %H:%M:%S"
                            )
                            last_t_PST = convert_datetime_timezone(last_t_ID_tz, ID_tz, 'America/Los_Angeles')
                            last_t_dict[SN] = last_t_PST
                        
                print("Waiting for connection...")
            time.sleep(
                1
            )  # Sleep for a short while to ensure that the operations for this minute are not repeated

            ################################
            ### In-hour automatic trigger ##
            ################################
            s.listen()
            conn, addr = s.accept()  # continue accepting and checking connection
            print("connection established")
            if addr[0] == "212.13.201.42":
                with conn:
                    print(f"Connected at {et_str} by", addr)
                    msg = conn.recv(1024)
                    data_dict = trans_data(msg)
                    print(data_dict)
                    if list(data_dict["data"]["data_types"].keys())[0] == "interval":
                        SN = str(data_dict["data"]["serial"])
                        # skip sensors that are not in the sensor_IDs list
                        if SN in sensor_IDs:
                            print("Search sensor: " + str(SN))
                            print(f"Search start time is: {st_str}.")
                            print(f"Search end time is: {et_str}.")
                            data = get_data(SN, ID_tz, st, et)
                            export_data(SN, ID_tz, data, last_t_dict, output_path)
                            if data:
                                # convert last_t back to PST
                                last_t_ID_tz = datetime.strptime(
                                    data[-1]["datetime"], "%Y-%m-%d %H:%M:%S"
                                )
                                last_t_PST = convert_datetime_timezone(last_t_ID_tz, ID_tz, 'America/Los_Angeles')
                                last_t_dict[SN] = last_t_PST
            print("Waiting for connection...")

        except Exception as e:
            if not isinstance(e, BlockingIOError):
                print(e)
            continue
