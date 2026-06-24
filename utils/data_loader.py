import os
import yaml


# Base directory is the project root (one level above utils/)
BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


class DataLoader:
    def __init__(self, data_file=None):
        self.data_file = data_file or os.path.join(BASE_DIR, "tests", "data", "test_data.yaml")

    def load(self):
        with open(os.path.abspath(self.data_file), "r", encoding="utf-8") as stream:
            return yaml.safe_load(stream)
