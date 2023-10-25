class Sensor:

    def __init__(self, name, id):
        self.name = name
        self.id = id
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
