from .base_page import BasePage


class HomePage(BasePage):
    def is_app_launched(self):
        return bool(getattr(self.driver, "session_id", None))

    def current_package(self):
        """Get current package (Android) or bundle ID (iOS)."""
        if self.is_android():
            return getattr(self.driver, "current_package", None)
        elif self.is_ios():
            return getattr(self.driver, "current_bundle_id", None)
        return None

    def current_activity(self):
        """Get current activity (Android) or driver info (iOS)."""
        if self.is_android():
            return getattr(self.driver, "current_activity", None)
        elif self.is_ios():
            # iOS doesn't have activities, return a placeholder
            return "AppDelegate"
        return None

    def is_on_login_screen(self, timeout=15):
        """Check if the app is on the login screen."""
        if self.is_android():
            login_locator = (
                AppiumBy.ANDROID_UIAUTOMATOR,
                'new UiSelector().className("android.widget.EditText").instance(0)'
            )
        elif self.is_ios():
            login_locator = (
                AppiumBy.ACCESSIBILITY_ID,
                "Username"
            )
        else:
            return False
        
        return self.is_displayed(login_locator, timeout=timeout)
