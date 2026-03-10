import json
import os


class TaskManager:
    FILE = "migration_status.json"

    def __init__(self):

        if os.path.exists(self.FILE):

            with open(self.FILE) as f:

                self.data = json.load(f)

        else:

            self.data = {}

    def save(self):

        with open(self.FILE, "w") as f:
            json.dump(self.data, f, indent=2)

    def is_finished(self, db, table):

        return self.data.get(db, {}).get(table) == "FINISHED"

    def mark_finished(self, db, table):

        if db not in self.data:
            self.data[db] = {}

        self.data[db][table] = "FINISHED"

        self.save()