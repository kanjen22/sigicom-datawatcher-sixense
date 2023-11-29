# -*- coding: utf-8 -*-
"""
Created on Sat Aug 28 11:33:21 2021

@author: zhangwei.ning
"""

from datetime import timedelta
import socket
from API_helpers import *
from API_Update_helper import *
import threading
listening = True

# ---------- log in credential ------------
user = 'user'
token = '7569:54e8b0f9c2156fcd9e764e4511d7e267df79c37f76e26b06a643eed324f7864b'
header = {'Accept': 'application/json', 'Content-Type': 'application/json'}


def handle_user_input():
    global listening
    while True:
        user_input = input("Press [q/Q] key to stop listening: ")
        if user_input:
            # Set the listening variable to False to stop listening
            listening = False
            break


def dataWatcher(external_IP, port_No, output_path, sensor_IDs) -> None:
    # update url to API server
    uploadURL(external_IP, port_No, sensor_IDs)

    # connect to the port listening to API
    HOST = ''

    s = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    s.bind((HOST, int(port_No)))

    last_t = datetime.now() - timedelta(0, 7200)
    last_t_dict = {sensor_ID: last_t for sensor_ID in sensor_IDs}

    # Create and start the thread for user input handling
    user_input_thread = threading.Thread(target=handle_user_input)
    user_input_thread.start()

    # wait_start = datetime.now()
    while listening:
        s.listen()
        print('Waiting for connection...')
        # # check wait-time
        # if datetime.now() - wait_start > timedelta(minutes=3):
        #     wait = input('3 min reached, continue waiting? [Y/N]: ')
        #     if wait in ['n', 'N']:
        #         break
        conn, addr = s.accept()
        print('connection established')
        if addr[0] == '212.13.201.42':
            with conn:
                now = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
                print(f'Connected at {now} by', addr)
                msg = conn.recv(1024)
                try:
                    data_dict = trans_data(msg)
                    print(data_dict)
                    if list(data_dict['data']['data_types'].keys())[0] == 'interval':
                        SN = data_dict['data']['serial']
                        
                        et = datetime.now()
                        st = et - timedelta(0, 4500)
                        et_str = et.strftime("%Y-%m-%d %H:%M")
                        st_str = st.strftime("%Y-%m-%d %H:%M")
                        print('Search sensor: ' + str(SN))
                        print(f'Search start time is: {st_str}.')
                        print(f'Search end time is: {et_str}.')
                        # skip sensors that are not in the sensor_IDs list
                        if str(SN) in sensor_IDs:
                            data = get_data(SN, st, et)
                            export_data(SN, data, last_t_dict, output_path)
                            last_t_dict[str(SN)] = et
                except Exception as e:
                    print(e)
                    continue
