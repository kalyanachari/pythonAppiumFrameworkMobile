"""
Configuration Settings for Mobile App Automation Framework.

This module provides a centralized configuration class that supports:
- Android UiAutomator2 and iOS XCUITest platforms
- DEV / QA / UAT / PROD environment profiles
- Environment variable overrides from Azure DevOps Pipeline Variables
- Secure handling of sensitive credentials (passwords)

Usage:
    from config.settings import Config

    config = Config()
    # Get platform-specific settings
    caps = config.get_android_capabilities()
    caps = config.get_ios_capabilities()
"""

import os
from pathlib import Path
from typing import Optional, Dict, Any

from config.env_loader import EnvLoader, EnvLoaderError


# =============================================================================
# Environment Profiles
# =============================================================================
# Each environment can have different timeouts, implicit waits, etc.
# Azure DevOps variables will override these for CI/CD execution.

ENV_PROFILES: Dict[str, Dict[str, Any]] = {
    "local": {
        "timeout": 30,
        "implicit_wait": 15,
    },
    "dev": {
        "timeout": 30,
        "implicit_wait": 15,
    },
    "qa": {
        "timeout": 60,
        "implicit_wait": 20,
    },
    "uat": {
        "timeout": 60,
        "implicit_wait": 20,
    },
    "prod": {
        "timeout": 90,
        "implicit_wait": 25,
    },
}


class Config:
    """
    Centralized configuration class for the Mobile App Automation Framework.

    Supports:
    - Android UiAutomator2 platform
    - iOS XCUITest platform
    - Multiple environments: local, dev, qa, uat, prod

    Environment variable priority (highest to lowest):
      1. Azure DevOps Pipeline Variables
      2. OS Environment Variables
      3. .env file
      4. Default values from ENV_PROFILES
    """

    def __init__(self, env_loader: Optional[EnvLoader] = None):
        """
        Initialize the configuration.

        Args:
            env_loader: Optional EnvLoader instance. Creates one if not provided.
        """
        self._env_loader = env_loader or EnvLoader()
        self._environment = self._resolve_environment()
        self._profile = ENV_PROFILES.get(self._environment, ENV_PROFILES["local"])

    def _resolve_environment(self) -> str:
        """
        Resolve the active environment.

        Priority:
          1. Azure DevOps variable (ADO_ENVIRONMENT or ENVIRONMENT)
          2. OS environment variable
          3. .env file value
          4. Default to 'local'

        Returns:
            The resolved environment name.

        Raises:
            EnvLoaderError: If the resolved environment is not valid.
        """
        # Check for Azure DevOps environment variable first
        ado_env = os.environ.get("ADO_ENVIRONMENT") or os.environ.get("ENVIRONMENT")
        if ado_env and ado_env.lower() in ENV_PROFILES:
            return ado_env.lower()

        # Fall back to env_loader
        env = self._env_loader.get("ENVIRONMENT", "local", validate=False)
        if env.lower() not in ENV_PROFILES:
            raise EnvLoaderError(
                f"Invalid environment '{env}'. "
                f"Valid environments: {list(ENV_PROFILES.keys())}"
            )
        return env.lower()

    @property
    def environment(self) -> str:
        """Get the active environment name."""
        return self._environment

    @property
    def env_loader(self) -> EnvLoader:
        """Get the EnvLoader instance."""
        return self._env_loader

    def get(self, key: str, default: Optional[str] = None, validate: bool = True) -> Optional[str]:
        """
        Get an environment variable value through the EnvLoader.

        Args:
            key: The environment variable name.
            default: Default value if the variable is not set.
            validate: If True, validate that required variables are set.

        Returns:
            The environment variable value, or default if not set.
        """
        return self._env_loader.get(key, default, validate)

    # -------------------------------------------------------------------------
    # Android UiAutomator2 Capabilities
    # -------------------------------------------------------------------------

    def get_android_capabilities(
        self,
        app_path: Optional[str] = None,
        emulator_mode: Optional[str] = None,
    ) -> Dict[str, Any]:
        """
        Get Android UiAutomator2 Appium capabilities.

        Args:
            app_path: Optional custom app path. If not provided, uses config.yaml or default.
            emulator_mode: Optional emulator mode ('head' or 'headless').
                          If not provided, falls back to config.yaml or defaults to 'head'.

        Returns:
            Dictionary of Android UiAutomator2 capabilities.
        """
        # Get app path from env or fall back to config.yaml
        if app_path is None:
            app_path = os.environ.get("ANDROID_APP_PATH")
            if not app_path:
                # Try loading from config.yaml
                try:
                    from utils.config_loader import ConfigLoader
                    config_loader = ConfigLoader()
                    apk_name = config_loader.get("app", "android", "apkName", default="Aikya_build_12.apk")
                    app_path = os.path.join(
                        Path(__file__).resolve().parent.parent,
                        "MobileApp",
                        apk_name,
                    )
                except Exception:
                    app_path = None

        # Determine emulator mode - command line overrides config.yaml
        if emulator_mode is None:
            try:
                from utils.config_loader import ConfigLoader
                config_loader = ConfigLoader()
                emulator_mode = config_loader.get("emulator", "mode", default="head")
            except Exception:
                emulator_mode = "head"

        # Build capabilities using env_loader values
        caps = {
            "platformName": "Android",
            "automationName": "UiAutomator2",
            "appium:platformVersion": self._env_loader.get("ANDROID_PLATFORM_VERSION", "13.0"),
            "appium:deviceName": self._env_loader.get("ANDROID_DEVICE_NAME", "Android Emulator"),
            "appium:udid": self._env_loader.get("ANDROID_UDID", "emulator-5554"),
            "appium:appPackage": self._env_loader.get("ANDROID_APP_PACKAGE", "com.example.app"),
            "appium:appActivity": self._env_loader.get("ANDROID_APP_ACTIVITY", ".MainActivity"),
            "appium:autoGrantPermissions": True,
            "appium:noReset": False,
            "appium:fullReset": False,
            "appium:newCommandTimeout": self._profile.get("timeout", 30),
            "appium:implicitWait": self._profile.get("implicit_wait", 15),
        }

        # Add AVD capability so Appium auto-starts the emulator if not running
        try:
            from utils.config_loader import ConfigLoader
            config_loader = ConfigLoader()
            avd_name = config_loader.get("emulator", "avd", default=None)
            if avd_name:
                caps["appium:avd"] = avd_name
        except Exception:
            pass

        # Add emulator path capability for Windows to help Appium find the emulator
        emulator_path = os.environ.get("ANDROID_EMULATOR_PATH", "")
        if emulator_path:
            caps["appium:emulatorPath"] = emulator_path
        else:
            # Default Windows emulator path
            caps["appium:emulatorPath"] = "C:\\Users\\kalyanachari.s\\AppData\\Local\\Android\\Sdk\\tools\\emulator.exe"

        # Add app path if provided
        if app_path:
            caps["appium:app"] = app_path

        # Add isHeadless capability based on emulator mode
        # 'head' mode = False (visual output - headed mode)
        # 'headless' mode = True (no visual output - headless mode)
        if emulator_mode and emulator_mode.lower() == "headless":
            caps["appium:isHeadless"] = True
        else:
            caps["appium:isHeadless"] = False

        # Add optional capabilities
        self._add_optional_caps(caps, "android")

        return caps

    def get_android_server_url(self) -> str:
        """
        Get the Android Appium server URL.

        Returns:
            The Appium server URL for Android.
        """
        return self._env_loader.get("ANDROID_APPIUM_SERVER_URL", "http://127.0.0.1:4723")

    def get_android_app_path(self) -> Optional[str]:
        """
        Get the Android app path from environment variables or config.yaml.

        Returns:
            Android app path if set, None otherwise.
        """
        # Check environment variable first
        app_path = os.environ.get("ANDROID_APP_PATH")
        if app_path:
            return app_path

        # Try loading from config.yaml
        try:
            from utils.config_loader import ConfigLoader
            config_loader = ConfigLoader()
            apk_name = config_loader.get("app", "android", "apkName", default="Aikya_build_12.apk")
            return os.path.join(
                Path(__file__).resolve().parent.parent,
                "MobileApp",
                apk_name,
            )
        except Exception:
            return None

    # -------------------------------------------------------------------------
    # iOS XCUITest Capabilities
    # -------------------------------------------------------------------------

    def get_ios_capabilities(self, app_path: Optional[str] = None) -> Dict[str, Any]:
        """
        Get iOS XCUITest Appium capabilities.

        Args:
            app_path: Optional custom app path (.ipa). If not provided, uses bundleId.

        Returns:
            Dictionary of iOS XCUITest capabilities.
        """
        # Get app path or bundle ID
        if app_path is None:
            app_path = os.environ.get("IOS_APP_PATH")
            if not app_path:
                # Try loading from config.yaml
                try:
                    from utils.config_loader import ConfigLoader
                    config_loader = ConfigLoader()
                    bundle_id = config_loader.get("app", "ios", "bundleId", default="com.example.app")
                    caps = {
                        "platformName": "iOS",
                        "automationName": "XCUITest",
                        "appium:platformVersion": self._env_loader.get("IOS_PLATFORM_VERSION", "17.0"),
                        "appium:deviceName": self._env_loader.get("IOS_DEVICE_NAME", "iPhone 14"),
                        "appium:udid": self._env_loader.get("IOS_UDID", "auto"),
                        "appium:bundleId": bundle_id,
                    }
                except Exception:
                    caps = {
                        "platformName": "iOS",
                        "automationName": "XCUITest",
                        "appium:platformVersion": self._env_loader.get("IOS_PLATFORM_VERSION", "17.0"),
                        "appium:deviceName": self._env_loader.get("IOS_DEVICE_NAME", "iPhone 14"),
                        "appium:udid": self._env_loader.get("IOS_UDID", "auto"),
                        "appium:bundleId": self._env_loader.get("IOS_BUNDLE_ID", "com.example.app"),
                    }
        else:
            caps = {
                "platformName": "iOS",
                "automationName": "XCUITest",
                "appium:platformVersion": self._env_loader.get("IOS_PLATFORM_VERSION", "17.0"),
                "appium:deviceName": self._env_loader.get("IOS_DEVICE_NAME", "iPhone 14"),
                "appium:udid": self._env_loader.get("IOS_UDID", "auto"),
                "appium:app": app_path,
            }

        # Add common iOS capabilities
        caps["appium:autoAcceptAlerts"] = True
        caps["appium:noReset"] = False
        caps["appium:newCommandTimeout"] = self._profile.get("timeout", 30)
        caps["appium:implicitWait"] = self._profile.get("implicit_wait", 15)

        # Add optional capabilities
        self._add_optional_caps(caps, "ios")

        return caps

    def get_ios_server_url(self) -> str:
        """
        Get the iOS Appium server URL.

        Returns:
            The Appium server URL for iOS.
        """
        return self._env_loader.get("IOS_APPIUM_SERVER_URL", "http://127.0.0.1:4723")

    def get_ios_app_path(self) -> Optional[str]:
        """
        Get the iOS app path from environment variables.

        Returns:
            iOS app path if set, None otherwise.
        """
        return os.environ.get("IOS_APP_PATH")

    # -------------------------------------------------------------------------
    # Environment-specific settings
    # -------------------------------------------------------------------------

    def get_profile_setting(self, key: str, default: Any = None) -> Any:
        """
        Get a setting from the current environment profile.

        Args:
            key: The setting key (e.g., 'timeout', 'implicit_wait').
            default: Default value if the key is not found.

        Returns:
            The setting value, or default if not found.
        """
        return self._profile.get(key, default)

    def get_timeout(self) -> int:
        """
        Get the timeout for the current environment.

        Returns:
            Timeout value in seconds.
        """
        return self._profile.get("timeout", 30)

    def get_implicit_wait(self) -> int:
        """
        Get the implicit wait for the current environment.

        Returns:
            Implicit wait value in seconds.
        """
        return self._profile.get("implicit_wait", 15)

    # -------------------------------------------------------------------------
    # Utility methods
    # -------------------------------------------------------------------------

    def is_azure_devops(self) -> bool:
        """
        Check if running in Azure DevOps pipeline.

        Returns:
            True if running in Azure DevOps CI/CD.
        """
        return self._env_loader.is_azure_devops()

    def is_sensitive(self, key: str) -> bool:
        """
        Check if an environment variable is sensitive.

        Args:
            key: The environment variable name.

        Returns:
            True if the variable is considered sensitive.
        """
        return self._env_loader.is_sensitive(key)

    def get_info(self) -> Dict[str, Any]:
        """
        Get configuration info (without sensitive values like passwords).

        Returns:
            Dictionary with non-sensitive configuration info.
        """
        return {
            "environment": self._environment,
            "android": {
                "server_url": self.get_android_server_url(),
                "device_name": self._env_loader.get("ANDROID_DEVICE_NAME"),
                "platform_version": self._env_loader.get("ANDROID_PLATFORM_VERSION"),
                "app_package": self._env_loader.get("ANDROID_APP_PACKAGE"),
            },
            "ios": {
                "server_url": self.get_ios_server_url(),
                "device_name": self._env_loader.get("IOS_DEVICE_NAME"),
                "platform_version": self._env_loader.get("IOS_PLATFORM_VERSION"),
                "bundle_id": self._env_loader.get("IOS_BUNDLE_ID"),
            },
            "azure_devops": self.is_azure_devops(),
        }

    def _add_optional_caps(self, caps: Dict[str, Any], platform: str) -> None:
        """
        Add optional capabilities from environment variables.

        Args:
            caps: The capabilities dictionary to update.
            platform: The platform name ('android' or 'ios').
        """
        # Optional: locale capabilities
        locale = os.environ.get(f"{platform.upper()}_LOCALE")
        if locale:
            caps[f"appium:{platform}locale"] = locale

        # Optional: language capabilities
        language = os.environ.get(f"{platform.upper()}_LANGUAGE")
        if language:
            caps[f"appium:{platform}language"] = language

        # Optional: no sign-in prompt
        no_signin = os.environ.get(f"{platform.upper()}_NO_SIGN_IN_PROMPT", "false").lower()
        if no_signin == "true":
            caps[f"appium:noSignInPrompt"] = True

        # Optional: clear system buttons
        clear_sys_buttons = os.environ.get(f"{platform.upper()}_CLEAR_SYSTEM_BUTTONS", "true").lower()
        if clear_sys_buttons == "true":
            caps[f"appium:clearSystemButtons"] = True
