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
user = 'user'
token = '7569:54e8b0f9c2156fcd9e764e4511d7e267df79c37f76e26b06a643eed324f7864b'
header = {'Accept': 'application/json', 'Content-Type': 'application/json'}

def dataWatcher(external_IP, port_No, output_path, sensor_IDs) -> None:
    # update url to API server
    uploadURL(external_IP, port_No, sensor_IDs)

    # connect to the port listening to API
    HOST = ''
    s = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    s.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
    s.bind((HOST, int(port_No)))
    # s.listen()
    print('Waiting for connection...')
    s.setblocking(False)  # Set the socket to non-blocking
    
    last_t = datetime.now() - timedelta(0, 7200)
    last_t_dict = {sensor_ID: last_t for sensor_ID in sensor_IDs}

    while listening:
        try:
            s.listen()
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
                            SN = str(data_dict['data']['serial'])
                            # skip sensors that are not in the sensor_IDs list
                            if SN in sensor_IDs:
                                et = datetime.now()
                                st = et - timedelta(0, 4500)
                                et_str = et.strftime("%Y-%m-%d %H:%M")
                                st_str = st.strftime("%Y-%m-%d %H:%M")
                                print('Search sensor: ' + str(SN))
                                print(f'Search start time is: {st_str}.')
                                print(f'Search end time is: {et_str}.')
                                data = get_data(SN, st, et)
                                export_data(SN, data, last_t_dict, output_path)
                                if data:
                                    last_t = datetime.strptime(data[-1]['datetime'], '%Y-%m-%d %H:%M:%S')
                                    last_t_dict[SN] = last_t
                    except Exception as e:
                        print(e)
                        continue
        except BlockingIOError:
            # No connection available, proceed to check the time
            pass
        
        # Check if the current time is at the start of a new minute
        et = datetime.now()
        st = et - timedelta(0, 4500)
        et_str = et.strftime("%Y-%m-%d %H:%M")
        st_str = st.strftime("%Y-%m-%d %H:%M")
        if et.minute == 10 and et.second == 0:
            for SN in sensor_IDs:
                if et - last_t_dict[SN] > timedelta(minutes=10):
                    print('Manual Hourly Search sensor: ' + str(SN))
                    print(f'Search start time is: {st_str}.')
                    print(f'Search end time is: {et_str}.')
                    data = get_data(SN, st, et)
                    export_data(SN, data, last_t_dict, output_path)
                    if data:
                        last_t = datetime.strptime(data[-1]['datetime'], '%Y-%m-%d %H:%M:%S')
                        last_t_dict[SN] = last_t
        # Sleep for a short while to ensure that the operations for this minute are not repeated
        time.sleep(1)   
