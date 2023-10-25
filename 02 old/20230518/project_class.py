class Project:

    def __init__(self, name, id):
        self.name = name
        self.id = id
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
