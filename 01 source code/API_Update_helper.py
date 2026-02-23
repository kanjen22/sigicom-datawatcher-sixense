# -*- coding: utf-8 -*-
"""
Spyder Editor
This is a temporary script file.
"""
import requests
import json

# ---------- log in credential ------------
user = 'user'
token = '7569:54e8b0f9c2156fcd9e764e4511d7e267df79c37f76e26b06a643eed324f7864b'
header = {'Accept': 'application/json', 'Content-Type': 'application/json'}

def uploadURL(external_IP, port_No, sensor_IDs) -> None:
    for sensor_ID in sensor_IDs:
        project_url = f'http://{external_IP}:{port_No}'
        url = project_url
        para_I = {'data_types': {'transient': False, 'interval': True}, 'url': url}
        para_I = json.dumps(para_I)
        res = requests.post(
            f'https://soldataus.infralogin.com/api/v1/sensor/{sensor_ID}/data_watcher',
            headers=header,
            data=para_I,
            auth=(user, token)
            )
        if res.status_code == 204:
            print('Upload URL successfully!')
        else:
            raise Exception('Upload URL failed.')
