'''
*** This is used only for testing purpose ***
'''

from datetime import timedelta
from API_helpers import *
from API_Update_helper import *

def dataWatcher(output_path) -> None:
    # fixing tmp code
    SN = 104692
    sensor_IDs = [str(SN)]
    et = datetime.now() - timedelta(hours=36)
    st = et - timedelta(0, 4500)
    et_str = et.strftime("%Y-%m-%d %H:%M")
    st_str = st.strftime("%Y-%m-%d %H:%M")
    last_t = et - timedelta(0, 7200)
    last_t_dict = {sensor_ID: last_t for sensor_ID in sensor_IDs}

    print('Search sensor: ' + str(SN))
    print(f'Search start time is: {st_str}.')
    print(f'Search end time is: {et_str}.')
    # skip sensors that are not in the sensor_IDs list
    data = get_data(SN, st, et)
    export_data(SN, data, last_t_dict, output_path)
    last_t_dict[str(SN)] = et

output_path = "C:\\Users\\kanjen.liu\\OneDrive - VINCI Construction\\Desktop\\Tool Devs\\Sigicom\\Sigicom DataWatcher\\01 source code\\output\\"
dataWatcher(output_path)