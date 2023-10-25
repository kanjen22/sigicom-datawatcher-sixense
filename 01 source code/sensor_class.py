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
