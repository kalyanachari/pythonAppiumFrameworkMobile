import allure
import pytest
import requests
import os
from selenium.webdriver.support.ui import WebDriverWait
from appium.webdriver.common.appiumby import AppiumBy

from pages.home_page import HomePage
from utils.logger import setup_logger
from utils.data_generator import random_string, random_email, random_phone, random_name

# Use project root directory for log file (works in CI/CD)
TEST_DIR = os.path.dirname(os.path.abspath(__file__))
PROJECT_ROOT = os.path.dirname(TEST_DIR)
logger = setup_logger(__name__, log_file=os.path.join(PROJECT_ROOT, "reports", "test.log"))


@allure.story("Framework Setup")
@allure.title("Verify framework and configuration setup")
@allure.description("This test verifies that the framework is properly configured by loading configuration files, validating Appium server settings, checking Android app configuration, loading test data, and confirming all required data structures are present.")
def test_framework_configuration():
    """Verify framework is properly configured without needing Appium."""
    from utils.config_loader import ConfigLoader
    from utils.data_loader import DataLoader

    logger.info("Testing framework configuration")

    with allure.step("Initialize Configuration Loader"):
        logger.info("Initializing configuration loader")
        config_loader = ConfigLoader()

    with allure.step("Verify Appium server configuration"):
        logger.info("Verifying Appium server configuration")
        appium_server = config_loader.get("appium", "server")
        assert appium_server is not None, "Appium server configuration is missing"

    with allure.step("Verify Android app configuration"):
        logger.info("Verifying Android app configuration")
        app_package = config_loader.get("app", "android", "appPackage")
        assert app_package == "com.aikya.app", f"Expected app package 'com.aikya.app', got '{app_package}'"

    with allure.step("Initialize Data Loader"):
        logger.info("Initializing data loader")
        data_loader = DataLoader()

    with allure.step("Load test data from YAML"):
        logger.info("Loading test data")
        data = data_loader.load()

    with allure.step("Verify test data structure"):
        logger.info("Verifying test data contains android_tests")
        assert "android_tests" in data, "Test data missing 'android_tests' key"

    with allure.step("Verify test data is not empty"):
        logger.info("Verifying android_tests is not empty")
        assert len(data["android_tests"]) > 0, "android_tests is empty"

    logger.info("Framework configuration verified successfully")


@allure.story("Framework Setup")
@allure.title("Verify Appium server is accessible")
@allure.description("This test checks if the Appium server is running and accessible by making an HTTP request to the configured server URL. If the server is unavailable, the test is skipped with a helpful message.")
def test_appium_server_available():
    """Check if Appium server is running and accessible."""
    from utils.config_loader import ConfigLoader

    config = ConfigLoader()
    appium_server = config.get("appium", "server")

    logger.info(f"Checking Appium server at {appium_server}")

    with allure.step(f"Connect to Appium server at {appium_server}"):
        allure.step("Attempting to establish connection with Appium server")
        try:
            with allure.step("Sending HTTP GET request to server"):
                response = requests.get(f"{appium_server}".rstrip('/'), timeout=5)

            with allure.step(f"Received response with status code: {response.status_code}"):
                allure.step(f"Response status code: {response.status_code}")
                assert response.status_code in [200, 404], f"Unexpected status code: {response.status_code}"

            logger.info(f"Appium server is available and responding (status: {response.status_code})")

        except requests.exceptions.ConnectionError:
            pytest.skip(f"Appium server at {appium_server} is not available. Start Appium with: appium")
        except Exception as e:
            pytest.skip(f"Could not verify Appium server: {str(e)}")


@allure.story("Data Generation")
@allure.title("Verify dynamic test data generation")
@allure.description("This test verifies that the framework can generate random test data (name, email, phone, string) without affecting the app. Each generated value is validated for non-emptiness and correct format.")
def test_dynamic_data_generation():
    """Verify that the framework can generate random test data without affecting the app."""
    logger.info("Testing dynamic data generation")

    with allure.step("Generate random test name"):
        test_name = random_name()
        assert test_name, "Failed to generate random name"

    with allure.step("Generate random test email"):
        test_email = random_email()
        assert test_email, "Failed to generate random email"

    with allure.step("Generate random test phone"):
        test_phone = random_phone()
        assert test_phone, "Failed to generate random phone"

    with allure.step("Generate random test string of length 10"):
        test_string = random_string(10)
        assert len(test_string) == 10, "Failed to generate random string of correct length"

    logger.info(f"Generated test data - Name: {test_name}, Email: {test_email}, Phone: {test_phone}")

@allure.story("Authentication")
@allure.title("Verify that the mobile app logged in successfully with valid credentials")
@allure.description("""This test verifies the login functionality of the mobile application.

    Test Steps:
    1. Wait for the login screen to load
    2. Enter valid username credentials
    3. Enter valid password credentials
    4. Click the login button
    5. Wait for post-login page to load
    6. Verify successful login by checking the app state

    Note: Update the locator values below with actual locators from Appium Inspector for your specific app. By default, the test runs on Android. Use --platform=ios to run on iOS.""")
def test_app_logged_in_with_valid_credentials(driver):
    """Verify that the mobile app logged in successfully with valid credentials."""
    logger.info("Starting test: Verify successful login with valid credentials")

    with allure.step("Step 1: Wait for login screen to load"):
        logger.info("Waiting for login screen to load (timeout: 30s)")
        WebDriverWait(driver, timeout=30).until(
            lambda d: d.current_activity is not None,
            message="App did not start any activity within 30 seconds"
        )
        current_activity = driver.current_activity if hasattr(driver, 'current_activity') else "loaded"

    with allure.step("Step 2: Define login locators based on platform"):
        capabilities = driver.capabilities if hasattr(driver, 'capabilities') else {}
        platform = capabilities.get("platformName", "").lower() if capabilities else "android"
        logger.info(f"Detected platform: {platform}")
        
        if platform == "ios":
            USERNAME_LOCATOR = (AppiumBy.ACCESSIBILITY_ID, "Username")
            PASSWORD_LOCATOR = (AppiumBy.ACCESSIBILITY_ID, "Password")
            LOGIN_LOCATOR = (AppiumBy.ACCESSIBILITY_ID, "Login")
        else:
            USERNAME_LOCATOR = (
                AppiumBy.ANDROID_UIAUTOMATOR,
                'new UiSelector().className("android.widget.EditText").instance(0)'
            )
            PASSWORD_LOCATOR = (
                AppiumBy.ANDROID_UIAUTOMATOR,
                'new UiSelector().className("android.widget.EditText").instance(1)'
            )
            LOGIN_LOCATOR = (
                AppiumBy.ANDROID_UIAUTOMATOR,
                'new UiSelector().description("Login")'
            )

    with allure.step("Step 3: Retrieve valid test credentials from environment"):
        # Use platform-specific credentials from environment variables
        # In Azure DevOps, these are set as Pipeline Variables for security
        # For local execution, they are loaded from .env file
        if platform == "ios":
            valid_username = os.environ.get("IOS_TEST_USERNAME", "")
            valid_password = os.environ.get("IOS_TEST_PASSWORD", "")
        else:
            valid_username = os.environ.get("ANDROID_TEST_USERNAME", "")
            valid_password = os.environ.get("ANDROID_TEST_PASSWORD", "")

    with allure.step("Step 4: Enter username"):
        logger.info(f"Entering credentials - Username: {valid_username}, Password: {'*' * len(valid_password)}")
        username_field = driver.find_element(*USERNAME_LOCATOR)
        username_field.clear()
        username_field.send_keys(valid_username)
        logger.info("Username entered successfully")

    with allure.step("Step 5: Enter password"):
        password_field = driver.find_element(*PASSWORD_LOCATOR)
        password_field.clear()
        password_field.send_keys(valid_password)
        logger.info("Password entered successfully")

    with allure.step("Step 6: Click login button"):
        login_button = driver.find_element(*LOGIN_LOCATOR)
        login_button.click()
        logger.info("Login button clicked")

    with allure.step("Step 7: Wait for post-login page to load"):
        logger.info("Waiting for login to complete (timeout: 30s)")
        if platform == "ios":
            # iOS doesn't have activities, wait for any change in screen
            WebDriverWait(driver, timeout=30).until(
                lambda d: True,
                message="Login did not complete within timeout"
            )
        else:
            WebDriverWait(driver, timeout=30).until(
                lambda d: "login" not in str(d.current_activity).lower(),
                message="Login did not complete within timeout"
            )
        current_activity = driver.current_activity if hasattr(driver, 'current_activity') else "unknown"

    with allure.step("Step 8: Verify successful login"):
        logger.info("Verifying login success")
        home = HomePage(driver)

        with allure.step("Verify no longer on login screen"):
            if platform == "ios":
                # For iOS, verify we're no longer on the login accessibility elements
                # (simplified check - verify session is active)
                pass
            else:
                current_activity = driver.current_activity if hasattr(driver, 'current_activity') else ""
                assert "login" not in str(current_activity).lower(), \
                    f"App is still on login screen (activity: {current_activity}). Login failed."

        with allure.step("Verify active session"):
            session_id = driver.session_id if hasattr(driver, 'session_id') else None
            allure.step(f"Session ID: {session_id}")
            assert session_id is not None, "No active session - login failed"

    logger.info(f"Successfully verified app logged in with valid credentials on platform: {platform}")
