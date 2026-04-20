# -*- coding: utf-8 -*-
"""
Spyder Editor
This is a temporary script file.
"""
import requests
import json
from config import USER, TOKEN, HEADER

def uploadURL(external_IP, port_No, sensor_IDs) -> None:
    for sensor_ID in sensor_IDs:
        project_url = f'http://{external_IP}:{port_No}'
        url = project_url
        para_I = {'data_types': {'transient': False, 'interval': True}, 'url': url}
        para_I = json.dumps(para_I)
        res = requests.post(
            f'https://soldataus.infralogin.com/api/v1/sensor/{sensor_ID}/data_watcher',
            headers=HEADER,
            data=para_I,
            auth=(USER, TOKEN)
            )
        if res.status_code == 204:
            print('Upload URL successfully!')
        else:
            raise Exception(f'Upload URL failed for sensor {sensor_ID}. Please check the ID.')