import os
import yaml


# Base directory is the project root (one level above utils/)
BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


class DeviceManager:
    def __init__(self, device_file=None):
        self.device_file = device_file or os.path.join(BASE_DIR, "devices", "devices.yaml")
        with open(os.path.abspath(self.device_file), "r", encoding="utf-8") as file:
            self.devices = yaml.safe_load(file)

    def get_capabilities(self, platform, device_udid=None, emulator_mode=None, avd=None, simulator=None):
        platform_key = platform.lower()
        if platform_key not in self.devices:
            raise ValueError(f"Unsupported platform: {platform}")

        capabilities = dict(self.devices[platform_key])
        
        if platform_key == "android":
            if device_udid:
                capabilities["udid"] = device_udid
            elif avd:
                capabilities["avd"] = avd

            if emulator_mode and emulator_mode.lower() == "headless":
                capabilities["isHeadless"] = True
            elif emulator_mode and emulator_mode.lower() == "head":
                capabilities["isHeadless"] = False

            capabilities["app"] = os.path.join(BASE_DIR, "MobileApp", "Aikya_build_12.apk")
        elif platform_key == "ios":
            if device_udid:
                capabilities["udid"] = device_udid
            elif simulator:
                capabilities["deviceName"] = simulator
                capabilities["platformName"] = "iOS"
                capabilities["platformVersion"] = self.devices["ios"].get("platformVersion", "17.0")
                capabilities["automationName"] = "XCUITest"
                # For simulator, we don't need an app path - use the installed app on simulator
                # or provide the .ipa path
                ios_config = self.devices["ios"]
                if "bundleId" in ios_config:
                    capabilities["bundleId"] = ios_config["bundleId"]
                if "app" in ios_config:
                    capabilities["app"] = os.path.join(BASE_DIR, ios_config["app"])
            else:
                # Default to auto-detected device or simulator
                capabilities["udid"] = "auto"
                if "deviceName" not in capabilities:
                    capabilities["deviceName"] = "iPhone 14"

        return capabilities
