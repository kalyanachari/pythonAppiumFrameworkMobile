import os
import yaml


# Base directory is the project root (one level above utils/)
BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


class ConfigLoader:
    def __init__(self, config_path=None):
        self.config_path = config_path or os.path.join(BASE_DIR, "config", "config.yaml")
        with open(os.path.abspath(self.config_path), "r", encoding="utf-8") as stream:
            self._data = yaml.safe_load(stream)

    def get(self, *keys, default=None):
        value = self._data
        for key in keys:
            if not isinstance(value, dict) or key not in value:
                return default
            value = value[key]
        return value

    def get_android_caps(self):
        return {
            "platformName": "Android",
            "automationName": "UiAutomator2",
            "udid": self.get("appium", "android_udid"),
            "app": os.path.join(BASE_DIR, "MobileApp", "Aikya_build_12.apk"),
            "appPackage": self.get("app", "android", "appPackage"),
            "appActivity": self.get("app", "android", "appActivity"),
            "noReset": False,
            "fullReset": False,
            "autoGrantPermissions": True,
            "newCommandTimeout": self.get("appium", "timeout", default=240),
        }

    def get_ios_caps(self):
        return {
            "platformName": "iOS",
            "automationName": "XCUITest",
            "udid": self.get("appium", "ios_udid"),
            "bundleId": self.get("app", "ios", "bundleId"),
            "noReset": False,
            "autoAcceptAlerts": True,
            "newCommandTimeout": self.get("appium", "timeout", default=240),
        }
