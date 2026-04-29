from dataclasses import dataclass, field


class Sensor:
    def __init__(self, name, id, zone):
        self.name = name
        self.id = id
        self.zone = zone
        '''
        self.projects = {
            '722019': [a project object]
            ...
        }
        '''
        self.projects = {}

    def add_project(self, project):
        if project.id not in self.projects:
            self.projects[project.id] = project



class Project:
    def __init__(self, name, id, zone):
        self.name = name
        self.id = id
        self.zone = zone
        '''
        self.sensors = {
            '109307': [a sensor object]
            ...
        }
        '''
        self.sensors = {}

    def add_sensor(self, sensor):
        if sensor.id not in self.sensors:
            self.sensors[sensor.id] = sensor


@dataclass
class WatcherConfig:
    ip_address: str = None
    port_no: str = None
    output_path: str = None
    sensor_IDs: list = field(default_factory=list)
    server_tz: str = None
    include_freq: bool = False