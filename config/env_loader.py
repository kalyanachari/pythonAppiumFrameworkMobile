"""
Environment Configuration Loader for Mobile App Automation Framework.

This module provides a centralized way to load environment variables with the following
priority:
  1. Azure DevOps Pipeline Variables (highest priority - CI/CD)
  2. OS Environment Variables (if set externally)
  3. .env file (local development)
  4. Default values (lowest priority)

This ensures that Azure DevOps variables override local .env values when running in CI/CD.

SECURITY: Sensitive values (passwords) are NEVER logged or printed.
"""

import os
from pathlib import Path
from typing import Optional

# Try to import dotenv; if not available, skip loading .env file
try:
    from dotenv import load_dotenv # type: ignore

    _DOTENV_AVAILABLE = True
except ImportError:
    _DOTENV_AVAILABLE = False

# =============================================================================
# Constants
# =============================================================================

# Project root directory (parent of the config/ directory)
PROJECT_ROOT = Path(__file__).resolve().parent.parent

# Path to the .env file in the project root
ENV_FILE = PROJECT_ROOT / ".env"

# Valid environments
VALID_ENVIRONMENTS = {"local", "dev", "qa", "uat", "prod"}

# Sensitive keys that should NEVER be logged
SENSITIVE_KEYS = {
    "ANDROID_TEST_PASSWORD",
    "IOS_TEST_PASSWORD",
}

# All environment variable keys with defaults
ENV_VARIABLES = {
    # Android Appium Configuration (UiAutomator2)
    "ANDROID_APPIUM_SERVER_URL": "http://127.0.0.1:4723",
    "ANDROID_DEVICE_NAME": "Android Emulator",
    "ANDROID_PLATFORM_VERSION": "13.0",
    "ANDROID_UDID": "emulator-5554",
    "ANDROID_APP_PACKAGE": "com.example.app",
    "ANDROID_APP_ACTIVITY": ".MainActivity",

    # iOS Appium Configuration (XCUITest)
    "IOS_APPIUM_SERVER_URL": "http://127.0.0.1:4723",
    "IOS_DEVICE_NAME": "iPhone 14",
    "IOS_PLATFORM_VERSION": "17.0",
    "IOS_UDID": "auto",
    "IOS_BUNDLE_ID": "com.example.app",

    # Authentication Credentials - Android
    "ANDROID_TEST_USERNAME": "username@example.com",
    "ANDROID_TEST_PASSWORD": "SecurePassword123",

    # Authentication Credentials - iOS
    "IOS_TEST_USERNAME": "username@example.com",
    "IOS_TEST_PASSWORD": "SecurePassword123",

    # Environment
    "ENVIRONMENT": "local",
}


class EnvLoaderError(Exception):
    """Custom exception for environment loader errors."""
    pass


class EnvLoader:
    """
    Centralized environment variable loader.

    Loads variables in this priority order:
      1. Azure DevOps Pipeline Variables (os.environ takes precedence over .env)
      2. OS Environment Variables
      3. .env file (local development)
      4. Default values

    Usage:
        env = EnvLoader()
        server_url = env.get("ANDROID_APPIUM_SERVER_URL")
        is_ado = env.is_azure_devops()
    """

    def __init__(self, env_file: Optional[Path] = None):
        """
        Initialize the environment loader.

        Args:
            env_file: Optional path to .env file. Defaults to PROJECT_ROOT/.env
        """
        if env_file is not None:
            self.env_file = env_file
        else:
            self.env_file = ENV_FILE

        # Load .env file if available
        self._load_dotenv()

        # Validate the environment setting
        self._validate_environment()

    def _load_dotenv(self) -> None:
        """
        Load variables from .env file if it exists and python-dotenv is available.

        NOTE: We do NOT overwrite os.environ variables that are already set,
        because Azure DevOps pipeline variables take precedence.
        """
        if not _DOTENV_AVAILABLE:
            # If dotenv is not installed, skip silently for CI/CD environments
            if self._is_azure_devops():
                return
            raise EnvLoaderError(
                "python-dotenv is not installed. Install it with: pip install python-dotenv"
            )

        if not self.env_file.exists():
            # If .env file doesn't exist, check if we're in CI/CD
            if self._is_azure_devops():
                return
            raise EnvLoaderError(
                f".env file not found at: {self.env_file}. "
                "Copy .env.example to .env and configure it."
            )

        # Load .env without overwriting existing environment variables
        # This ensures ADO variables take precedence
        load_dotenv(self.env_file, override=False)

    def _validate_environment(self) -> None:
        """Validate that the environment setting is one of the valid environments."""
        env = self.get("ENVIRONMENT", "local")
        if env not in VALID_ENVIRONMENTS:
            raise EnvLoaderError(
                f"Invalid environment: '{env}'. Valid environments are: {VALID_ENVIRONMENTS}"
            )

    def _is_azure_devops(self) -> bool:
        """
        Check if running in Azure DevOps pipeline.

        Returns:
            True if running in Azure DevOps CI/CD.
        """
        return os.environ.get("AGENT_JOBNAME") is not None or \
               os.environ.get("SYSTEM_TEAMPROJECTID") is not None

    def is_azure_devops(self) -> bool:
        """
        Check if running in Azure DevOps pipeline.

        Returns:
            True if running in Azure DevOps CI/CD.
        """
        return self._is_azure_devops()

    def get(
        self,
        key: str,
        default: Optional[str] = None,
        validate: bool = True,
    ) -> Optional[str]:
        """
        Get an environment variable value.

        Priority: Azure DevOps Variables > OS Environment > .env file > Default

        Args:
            key: The environment variable name.
            default: Default value if the variable is not set.
            validate: If True, validate that required variables are set.

        Returns:
            The environment variable value, or default if not set.

        Raises:
            EnvLoaderError: If validate=True and a required variable is not set.
        """
        # Check if the key is in ENV_VARIABLES for validation
        if validate and key in ENV_VARIABLES and not default:
            default = ENV_VARIABLES[key]

        value = os.environ.get(key, default)

        # Validate required variables are set (except sensitive ones)
        if validate and value is None and key not in SENSITIVE_KEYS:
            if key in ENV_VARIABLES:
                raise EnvLoaderError(
                    f"Required environment variable '{key}' is not set. "
                    f"Set it in .env file or Azure DevOps pipeline variables."
                )

        return value

    def is_sensitive(self, key: str) -> bool:
        """
        Check if an environment variable is sensitive.

        Args:
            key: The environment variable name.

        Returns:
            True if the variable is considered sensitive.
        """
        return key in SENSITIVE_KEYS

    def log_info(self, logger=None) -> None:
        """
        Log environment information (NEVER logs sensitive values like passwords).

        Args:
            logger: Optional logger instance. Uses print if None.
        """
        info = {
            "ENVIRONMENT": self.get("ENVIRONMENT", "local"),
            "ANDROID_APPIUM_SERVER_URL": self.get("ANDROID_APPIUM_SERVER_URL"),
            "ANDROID_DEVICE_NAME": self.get("ANDROID_DEVICE_NAME"),
            "ANDROID_PLATFORM_VERSION": self.get("ANDROID_PLATFORM_VERSION"),
            "ANDROID_UDID": self.get("ANDROID_UDID"),
            "IOS_APPIUM_SERVER_URL": self.get("IOS_APPIUM_SERVER_URL"),
            "IOS_DEVICE_NAME": self.get("IOS_DEVICE_NAME"),
            "IOS_PLATFORM_VERSION": self.get("IOS_PLATFORM_VERSION"),
            "IOS_UDID": self.get("IOS_UDID"),
            "AZURE_DEVOPS": self.is_azure_devops(),
        }

        log_msg = "\n".join(f"  {k}: {v}" for k, v in info.items())
        msg = f"Environment Configuration:\n{log_msg}"

        if logger:
            logger.info(msg)
        else:
            print(msg)

    def get_android_config(self) -> dict:
        """
        Get Android-specific configuration dictionary.

        Returns:
            Dictionary with Android Appium configuration.
        """
        return {
            "platformName": "Android",
            "automationName": "UiAutomator2",
            "appium:serverUrl": self.get("ANDROID_APPIUM_SERVER_URL"),
            "appium:deviceName": self.get("ANDROID_DEVICE_NAME"),
            "appium:platformVersion": self.get("ANDROID_PLATFORM_VERSION"),
            "appium:udid": self.get("ANDROID_UDID"),
            "appium:appPackage": self.get("ANDROID_APP_PACKAGE"),
            "appium:appActivity": self.get("ANDROID_APP_ACTIVITY"),
        }

    def get_ios_config(self) -> dict:
        """
        Get iOS-specific configuration dictionary.

        Returns:
            Dictionary with iOS Appium configuration.
        """
        return {
            "platformName": "iOS",
            "automationName": "XCUITest",
            "appium:serverUrl": self.get("IOS_APPIUM_SERVER_URL"),
            "appium:deviceName": self.get("IOS_DEVICE_NAME"),
            "appium:platformVersion": self.get("IOS_PLATFORM_VERSION"),
            "appium:udid": self.get("IOS_UDID"),
            "appium:bundleId": self.get("IOS_BUNDLE_ID"),
        }

    def get_app_path(self, platform: str) -> Optional[str]:
        """
        Get the app path for the specified platform.

        Args:
            platform: Platform name ('android' or 'ios').

        Returns:
            App path if set, None otherwise.
        """
        if platform.lower() == "android":
            return os.environ.get("ANDROID_APP_PATH")
        elif platform.lower() == "ios":
            return os.environ.get("IOS_APP_PATH")
        return None


# =============================================================================
# Module-level singleton instance
# =============================================================================

# Create a singleton instance for easy access
env = EnvLoader()
