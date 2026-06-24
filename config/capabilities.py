"""
Appium Capabilities Provider for Mobile App Automation Framework.

This module provides factory methods for generating Appium capabilities
for Android (UiAutomator2) and iOS (XCUITest) platforms.

Capabilities are sourced from:
  1. Azure DevOps Pipeline Variables (highest priority)
  2. OS Environment Variables
  3. .env file
  4. Default values

Usage:
    from config.capabilities import Capabilities

    caps = Capabilities()
    android_caps = caps.get_android_capabilities()
    ios_caps = caps.get_ios_capabilities()
"""

from typing import Optional, Dict, Any

from config.settings import Config


class Capabilities:
    """
    Factory class for generating Appium capabilities.

    Supports Android UiAutomator2 and iOS XCUITest platforms
    with environment-aware configuration.
    """

    def __init__(self, config: Optional[Config] = None):
        """
        Initialize the capabilities factory.

        Args:
            config: Optional Config instance. Creates one if not provided.
        """
        self._config = config or Config()

    def get_android_capabilities(
        self,
        app_path: Optional[str] = None,
        custom_caps: Optional[Dict[str, Any]] = None,
        emulator_mode: Optional[str] = None,
    ) -> Dict[str, Any]:
        """
        Generate Android UiAutomator2 capabilities.

        Args:
            app_path: Optional custom APK path.
            custom_caps: Optional additional capabilities to merge.
            emulator_mode: Optional emulator mode ('head' or 'headless') for Android.

        Returns:
            Dictionary of Android UiAutomator2 capabilities.

        Example:
            caps = Capabilities().get_android_capabilities()
            caps = Capabilities().get_android_capabilities(emulator_mode="head")
        """
        caps = self._config.get_android_capabilities(app_path, emulator_mode)

        # Merge custom capabilities if provided
        if custom_caps:
            caps.update(custom_caps)

        return caps

    def get_ios_capabilities(
        self,
        app_path: Optional[str] = None,
        custom_caps: Optional[Dict[str, Any]] = None,
    ) -> Dict[str, Any]:
        """
        Generate iOS XCUITest capabilities.

        Args:
            app_path: Optional custom IPA path.
            custom_caps: Optional additional capabilities to merge.

        Returns:
            Dictionary of iOS XCUITest capabilities.

        Example:
            caps = Capabilities().get_ios_capabilities()
            # {
            #     "platformName": "iOS",
            #     "automationName": "XCUITest",
            #     "appium:platformVersion": "17.0",
            #     ...
            # }
        """
        caps = self._config.get_ios_capabilities(app_path)

        # Merge custom capabilities if provided
        if custom_caps:
            caps.update(custom_caps)

        return caps

    def get_capabilities(
        self,
        platform: str,
        app_path: Optional[str] = None,
        custom_caps: Optional[Dict[str, Any]] = None,
        emulator_mode: Optional[str] = None,
    ) -> Dict[str, Any]:
        """
        Generate capabilities for the specified platform.

        Args:
            platform: Platform name ('android' or 'ios').
            app_path: Optional custom app path.
            custom_caps: Optional additional capabilities to merge.
            emulator_mode: Optional emulator mode ('head' or 'headless') for Android.

        Returns:
            Dictionary of platform-specific capabilities.

        Raises:
            ValueError: If the platform is not supported.

        Example:
            caps = Capabilities().get_capabilities("android")
            caps = Capabilities().get_capabilities("ios")
            caps = Capabilities().get_capabilities("android", emulator_mode="head")
        """
        platform = platform.lower()

        if platform == "android":
            return self.get_android_capabilities(app_path, custom_caps, emulator_mode=emulator_mode)
        elif platform == "ios":
            return self.get_ios_capabilities(app_path, custom_caps)
        else:
            raise ValueError(
                f"Unsupported platform: '{platform}'. "
                f"Supported platforms: android, ios"
            )

    def get_server_url(self, platform: str) -> str:
        """
        Get the Appium server URL for the specified platform.

        Args:
            platform: Platform name ('android' or 'ios').

        Returns:
            The Appium server URL.

        Raises:
            ValueError: If the platform is not supported.
        """
        platform = platform.lower()

        if platform == "android":
            return self._config.get_android_server_url()
        elif platform == "ios":
            return self._config.get_ios_server_url()
        else:
            raise ValueError(
                f"Unsupported platform: '{platform}'. "
                f"Supported platforms: android, ios"
            )

    def get_app_path(self, platform: str) -> Optional[str]:
        """
        Get the app path for the specified platform.

        Args:
            platform: Platform name ('android' or 'ios').

        Returns:
            App path if set, None otherwise.

        Raises:
            ValueError: If the platform is not supported.
        """
        platform = platform.lower()

        if platform == "android":
            return self._config.get_android_app_path()
        elif platform == "ios":
            return self._config.get_ios_app_path()
        else:
            raise ValueError(
                f"Unsupported platform: '{platform}'. "
                f"Supported platforms: android, ios"
            )

    def get_all(self) -> Dict[str, Any]:
        """
        Get all configuration info (without sensitive values like passwords).

        Returns:
            Dictionary with all non-sensitive configuration.

        Example:
            all_config = Capabilities().get_all()
            # {
            #     "environment": "local",
            #     "android": { ... },
            #     "ios": { ... },
            #     "azure_devops": False
            # }
        """
        return self._config.get_info()
