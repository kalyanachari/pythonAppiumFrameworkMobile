from appium import webdriver
from appium.options.android import UiAutomator2Options
from appium.options.ios import XCUITestOptions


class DriverFactory:
    @staticmethod
    def create_driver(server_url, capabilities):
        platform_name = capabilities.get("platformName", "Android").lower()
        
        if platform_name == "android":
            options = UiAutomator2Options()
        elif platform_name == "ios":
            options = XCUITestOptions()
        else:
            raise ValueError(f"Unsupported platform: {platform_name}")
        
        for key, value in capabilities.items():
            if key not in ["platformName", "automationName"]:
                setattr(options, key, value)
        
        driver = webdriver.Remote(command_executor=server_url, options=options)
        driver.implicitly_wait(15)
        return driver
