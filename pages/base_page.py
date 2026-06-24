from appium.webdriver.common.appiumby import AppiumBy
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC


class BasePage:
    def __init__(self, driver):
        self.driver = driver

    def find(self, locator, timeout=15):
        return WebDriverWait(self.driver, timeout).until(EC.presence_of_element_located(locator))

    def find_elements(self, locator, timeout=15):
        return WebDriverWait(self.driver, timeout).until(
            EC.presence_of_all_elements_located(locator)
        )

    def click(self, locator, timeout=15):
        element = self.find(locator, timeout)
        element.click()
        return element

    def send_keys(self, locator, text, timeout=15):
        element = self.find(locator, timeout)
        element.clear()
        element.send_keys(text)
        return element

    def get_text(self, locator, timeout=15):
        return self.find(locator, timeout).text

    def is_displayed(self, locator, timeout=10):
        try:
            return self.find(locator, timeout).is_displayed()
        except Exception:
            return False

    def wait_and_click(self, locator, timeout=15):
        """Wait for element and click."""
        element = WebDriverWait(self.driver, timeout).until(
            EC.element_to_be_clickable(locator)
        )
        element.click()

    def wait_and_get_text(self, locator, timeout=15):
        """Wait for element and get text."""
        element = WebDriverWait(self.driver, timeout).until(
            EC.visibility_of_element_located(locator)
        )
        return element.text

    def get_platform_name(self):
        """Get the current platform name from driver capabilities."""
        try:
            capabilities = self.driver.capabilities
            return capabilities.get("platformName", "").lower()
        except Exception:
            return "unknown"

    def is_android(self):
        """Check if running on Android."""
        return self.get_platform_name() == "android"

    def is_ios(self):
        """Check if running on iOS."""
        return self.get_platform_name() == "ios"
