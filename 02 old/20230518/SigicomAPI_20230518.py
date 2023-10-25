# -*- coding: utf-8 -*-
"""
Created on Thurs May 11 16:30:00 2023

@author: kanjen.liu
"""
import collections
from project_class import Project
from sensor_class import Sensor
from DataWatcher_helper import *
from read_serial import *


class ContinueI(Exception):
    pass


# ---------- log in credential ------------
user = 'user'
token = '7569:54e8b0f9c2156fcd9e764e4511d7e267df79c37f76e26b06a643eed324f7864b'
header = {'Accept': 'application/json', 'Content-Type': 'application/json'}
file_path = 'serial.txt'

if __name__ == '__main__':

    # ---------- build project and sensor structure ------------
    print('... extracting data ...')
    '''
    projects_data = {
        '719020': sensor object
        ...
    }
    sensors_data = {
        '109307': project object
        ...
    }
    '''
    projects_data, sensors_data = {}, {}
    projects = requests.get(f'https://soldataus.infralogin.com/api/v1/project', headers=header, auth=(user, token))
    projects = projects.json()
    for project in projects:
        if project['name'] == 'test':
            continue
        # project
        project_id, project_name = str(project['project_id']), project['name']
        if project_id not in projects_data:  # create project object
            projects_data[project_id] = Project(project_name, project_id)
        # sensor
        mps = requests.get(f'https://soldataus.infralogin.com{project["measure_point_url"]}', headers=header,
                           auth=(user, token))
        mps = mps.json()
        for mp in mps:
            sensor_id, sensor_name = str(mp['sensors'][0]['sensor_serial']), mp['name']
            if sensor_id not in sensors_data:
                sensors_data[sensor_id] = Sensor(sensor_name, sensor_id)
            # connect sensor and project
            projects_data[project_id].add_sensor(sensors_data[sensor_id])
            sensors_data[sensor_id].add_project(projects_data[project_id])

    # -------- Sigicom Tool --------
    print('--------- Welcome to Sigicom DataWatcher Tool -----------')
    while True:
        # ------- main menu --------
        main_menu = {
            '0': 'List all projects',
            '1': 'Look up project info',
            '2': 'List all sensors',
            '3': 'Look up sensor info',
            '4': 'Sigicom DataWatcher Tool',
            '5': 'Go to project',
        }
        print('========== Main Menu ===========')
        for key in main_menu.keys():
            print(f'%s\t\t%s' % (key, main_menu[key]))
        item = input('Select item: ')

        if item not in main_menu:
            print('Provide a valid option!\n')

        # list call projects
        elif item == '0':
            listProjects(projects_data)

        # look up project info
        elif item == '1':
            listProjects(projects_data)
            flag = True
            while flag:
                project_ID = input('Please enter the project No.: ')
                if project_ID not in projects_data:
                    print('Please provide a valid project No.')
                else:
                    p = projects_data[project_ID]
                    print('--------------------------------------')
                    print('Project Name: %s\nProject ID: %s' % (p.name, p.id))
                    print('Project sensors: \n' + '\n'.join([i + ' / ' + p.sensors[i].name for i in p.sensors.keys()]))
                    print('--------------------------------------')
                    flag = False

        # list all sensors
        elif item == '2':
            listSensors(sensors_data)

        # look up sensor info
        elif item == '3':
            listSensors(sensors_data)
            flag = True
            while flag:
                sensor_ID = input('Please enter the sensor No.: ')
                if sensor_ID not in sensors_data:
                    print('Please provide a valid project No.')
                else:
                    s = sensors_data[sensor_ID]
                    print('--------------------------------------')
                    print('Sensor Name: %s\nSensor ID: %s' % (s.name, s.id))
                    print(
                        'Sensor projects: \n' + '\n'.join([i + ' / ' + s.projects[i].name for i in s.projects.keys()]))
                    print('--------------------------------------')
                    flag = False

        # Sigicom DataWatcher Tool (with .txt)
        elif item == '4':
            search_sensor = True
            while search_sensor:
                try:
                    # load txt data
                    external_IP, port_No, sensor_IDs = read_serial(file_path)
                    # check all sensor No. is valid
                    for i in sensor_IDs:
                        if i not in sensors_data:
                            re_enter = input(
                                'Invalid sensor No. ''%s'' in txt file, please hit enter AFTER txt fix.' % i)
                            break
                    else:
                        # show info in read.txt and confirm with user
                        re_enter = input(f'Your external_IP is "{external_IP}" and port No is "{port_No}"'
                                         f', enter [y/Y] to re-run AFTER txt fix, else continue: ')
                        if re_enter in ['y', 'Y']:
                            continue
                        # ---- sensor SN input successful
                        dataWatcher(external_IP, port_No, sensor_IDs)
                except Exception as e:
                    print(e)
                    continue

        elif item == '5':
            # list all projects
            listProjects(projects_data)
            # user select project
            project_ID = input('Please select a project No. or close the window the exit: ')
            if project_ID not in projects_data:
                print('Please provide a valid project No.')
                continue
            print(f'========= {projects_data[project_ID].name} - {project_ID} selected ==========')
            inProject = True
            while inProject:
                project_dic = projects_data[project_ID]
                sensors_dic = project_dic['sensors']
                # ------- menu --------
                menu = {
                    0: 'Switch project',
                    1: 'List all sensors',
                    2: 'Sigicom DataWatcher Tool',
                    3: 'Plot historical data & export excel (last 2 hr data)'
                }
                print('========== Menu ===========')
                for key in menu.keys():
                    print(f'%d\t\t%s' % (key, menu[key]))
                item = int(input('Select item: '))
                if item not in menu:
                    print('Provide a valid option!\n')
                elif item == 0:
                    inProject = False
                    print('\n-------------- Switch project -----------------')
                elif item == 1:
                    # list all sensors of project
                    listSensors(sensors_dic)
                elif item == 2:
                    search_sensor = True
                    while search_sensor:
                        # list all sensors of project
                        listSensors(sensors_dic)
                        # user select project
                        sensor_IDs = input(
                            'Please select a sensor No. or hit ENTER to exit: (separated by , or enter "ALL")')
                        if not sensor_IDs:
                            break
                        try:
                            if sensor_IDs in ['All', 'ALL', 'all']:
                                sensor_IDs = list(sensors_dic.keys())
                            else:
                                sensor_IDs = sensor_IDs.split(',')
                                for ID in sensor_IDs:
                                    if ID not in sensors_dic:
                                        raise Exception('Please provide a valid sensor No.')
                            # ---- sensor SN input successful
                            input_IP_port = True
                            external_IP = port_No = None
                            while input_IP_port:
                                external_IP = input('Please input your external IP address: ')
                                port_No = input('Please input your port No for listening: ')
                                re_enter = input(f'Your external_IP is "{external_IP}" and port No is "{port_No}"'
                                                 f', enter [y/Y] to re-enter, else continue: ')
                                if re_enter not in ['y', 'Y']:
                                    input_IP_port = False

                            # external_IP = '52.173.83.202'
                            # port_No = 30935
                            dataWatcher(external_IP, port_No, sensor_IDs)
                        except Exception as e:
                            print(e)
                            continue
                elif item == 3:
                    search_sensor = True
                    while search_sensor:
                        # list all sensors of project
                        listSensors(sensors_dic)
                        # user select project
                        ID = input('Please select a sensor No. or hit ENTER to exit:')
                        if not ID:
                            break
                        try:
                            if ID not in sensors_dic:
                                raise Exception('Please provide a valid sensor No.')
                            # ---- sensor SN input successful
                            et = datetime.now().strftime("%Y-%m-%d %H:%M")
                            st = (datetime.now() - timedelta(0, 7200)).strftime("%Y-%m-%d %H:%M")
                            V, L, T, R = plot_data(ID, st, et, Type='intervals')

                            export_hist = True
                            while export_hist:
                                exp = input('Do you want to export historical data [y/n]? :')
                                if exp not in ['Y', 'y']:
                                    if exp not in ['N', 'n']:
                                        print('Please provide a valid input.')
                                        continue
                                    else:
                                        break
                                export_historical_data(ID, V, L, T, R)
                                export_hist = False
                            search_sensor = False
                        except Exception as e:
                            print(e)
                            continue
