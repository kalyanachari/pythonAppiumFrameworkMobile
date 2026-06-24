"""
Pytest Configuration for Mobile App Automation Framework.

This module provides pytest fixtures and configuration for:
- Android UiAutomator2 and iOS XCUITest platform selection
- Device/Appium server configuration
- Screenshot capture on test failure
- Allure report integration

Usage:
    pytest tests/ --platform android
    pytest tests/ --platform ios
    pytest tests/ --platform android -n 2

Environment Variables:
    These can be set in .env file or Azure DevOps pipeline variables:
    - ANDROID_APPIUM_SERVER_URL
    - ANDROID_DEVICE_NAME
    - ANDROID_PLATFORM_VERSION
    - ANDROID_UDID
    - ANDROID_APP_PACKAGE
    - ANDROID_APP_ACTIVITY
    - IOS_APPIUM_SERVER_URL
    - IOS_DEVICE_NAME
    - IOS_PLATFORM_VERSION
    - IOS_UDID
    - IOS_BUNDLE_ID
    - ENVIRONMENT (local, dev, qa, uat, prod)

    SENSITIVE values (never logged):
    - ANDROID_PASSWORD
    - IOS_PASSWORD
"""

import os
import sys
import time
import pytest
import allure

# Base directory is the project root (where conftest.py lives)
ROOT_DIR = os.path.dirname(os.path.abspath(__file__))
if ROOT_DIR not in sys.path:
    sys.path.insert(0, ROOT_DIR)

from config.settings import Config
from config.capabilities import Capabilities
from utils.config_loader import ConfigLoader, BASE_DIR
from utils.data_loader import DataLoader
from utils.driver_factory import DriverFactory
from utils.device_manager import DeviceManager
from utils.common import take_screenshot
from utils.logger import setup_logger

# Initialize configuration
config_loader = ConfigLoader()

# Initialize settings and capabilities
try:
    _settings = Config()
    _capabilities = Capabilities(_settings)
    _ENV_AVAILABLE = True
except Exception as e:
    _settings = None
    _capabilities = None
    _ENV_AVAILABLE = False
    _logger = setup_logger(__name__)
    _logger.warning(f"Environment configuration not available: {str(e)}")

# Module-level logger for general use
logger = setup_logger(__name__)


# =============================================================================
# Android Emulator Auto-Start Helper
# =============================================================================

def _start_android_emulator_if_needed(logger):
    """
    Check if Android emulator is running. If not, start it automatically.
    
    Args:
        logger: Logger instance for logging messages
    """
    try:
        # Check if any emulator is already running
        import subprocess
        result = subprocess.run(
            ["adb", "devices"],
            capture_output=True,
            text=True,
            timeout=10,
        )
        devices_output = result.stdout
        
        # Check if any emulator-555* device is connected
        is_emulator_running = "emulator-5554" in devices_output or "emulator-" in devices_output
        
        if is_emulator_running:
            logger.info("Android emulator is already running")
            return
        
        # Get AVD name from config
        avd_name = None
        try:
            avd_name = config_loader.get("emulator", "avd", default=None)
        except Exception:
            pass
        
        # Try to get from capabilities if config fails
        if not avd_name:
            try:
                avd_caps = _capabilities.get_android_capabilities() if _capabilities else {}
                avd_name = avd_caps.get("appium:avd")
            except Exception:
                pass
        
        # Default AVD name if not found
        if not avd_name:
            avd_name = "Galaxy_Nexus_API_34"
        
        # Get emulator path
        emulator_path = os.environ.get("ANDROID_EMULATOR_PATH", "")
        if not emulator_path:
            emulator_path = "C:\\Users\\kalyanachari.s\\AppData\\Local\\Android\\Sdk\\tools\\emulator.exe"
        
        logger.info(f"Starting Android emulator with AVD: {avd_name}")
        
        # Start emulator in background (detached)
        subprocess.Popen(
            [emulator_path, "-avd", avd_name],
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
            creationflags=subprocess.CREATE_NEW_PROCESS_GROUP,
        )
        
        # Wait for emulator to boot up
        logger.info(f"Waiting for emulator to boot up (up to 120 seconds)...")
        max_wait = 120
        wait_interval = 5
        elapsed = 0
        
        while elapsed < max_wait:
            result = subprocess.run(
                ["adb", "devices"],
                capture_output=True,
                text=True,
                timeout=10,
            )
            if "emulator-5554" in result.stdout or "emulator-" in result.stdout:
                # Wait a bit more for emulator to be fully ready
                time.sleep(10)
                logger.info("Android emulator is now running and ready")
                return
            time.sleep(wait_interval)
            elapsed += wait_interval
        
        logger.warning(f"Emulator may not have fully booted after {max_wait} seconds")
        
    except Exception as e:
        logger.warning(f"Failed to start Android emulator automatically: {str(e)}")
        logger.warning("Please start the emulator manually: emulator -avd Galaxy_Nexus_API_34")


# =============================================================================
# Appium Server Auto-Start Helper
# =============================================================================

def _find_appium_command():
    """
    Find the Appium executable path on Windows.
    
    Returns:
        str: Path to appium executable, or None if not found
    """
    import platform
    
    if platform.system() != "Windows":
        return "appium"
    
    # Common npm global bin directories on Windows
    npm_bin_paths = [
        os.path.join(os.environ.get("APPDATA", ""), "npm"),
        os.path.join(os.environ.get("LOCALAPPDATA", ""), "Programs\\nodejs"),
        os.path.join(os.environ.get("PROGRAMFILES", ""), "nodejs"),
    ]
    
    # Try each path
    for npm_bin in npm_bin_paths:
        # Try appium.cmd first (Windows batch file)
        appium_cmd = os.path.join(npm_bin, "appium.cmd")
        if os.path.exists(appium_cmd):
            return appium_cmd
        
        # Try appium.js (Node.js script)
        appium_js = os.path.join(npm_bin, "appium.js")
        if os.path.exists(appium_js):
            return appium_js
    
    # Try using where command to find appium
    try:
        result = subprocess.run(
            ["where", "appium"],
            capture_output=True,
            text=True,
            timeout=5,
        )
        if result.returncode == 0 and result.stdout.strip():
            # Return the first result
            first_line = result.stdout.strip().split("\n")[0]
            if os.path.exists(first_line):
                return first_line
    except Exception:
        pass
    
    return None


def _is_appium_server_running(server_url):
    """
    Check if Appium server is running and responding.
    
    Args:
        server_url: Appium server URL (e.g., http://127.0.0.1:4723)
    
    Returns:
        bool: True if server is running and responding, False otherwise
    """
    import requests
    try:
        # Check if server is responding by hitting the root endpoint
        response = requests.get(server_url, timeout=5)
        return response.status_code == 200
    except requests.exceptions.RequestException:
        return False
    except Exception:
        return False


def _start_appium_server_if_needed(server_url, logger):
    """
    Check if Appium server is running. If not, start it automatically.
    
    Args:
        server_url: Appium server URL (e.g., http://127.0.0.1:4723)
        logger: Logger instance for logging messages
    """
    try:
        # Check if Appium server is already running
        if _is_appium_server_running(server_url):
            logger.info(f"Appium server is already running at {server_url}")
            return
        
        # Parse server URL to get port
        port = 4723  # default port
        try:
            from urllib.parse import urlparse
            parsed = urlparse(server_url)
            port = parsed.port or 4723
        except Exception:
            pass
        
        logger.info(f"Appium server is not running at {server_url}. Starting it now...")
        
        # Find Appium executable
        appium_cmd = _find_appium_command()
        
        if appium_cmd is None:
            logger.error("Appium command not found. Please ensure Appium is installed and in PATH.")
            logger.warning("Please start Appium manually: appium --port 4723")
            return
        
        logger.info(f"Using Appium command: {appium_cmd}")
        
        # Start Appium server in background
        import subprocess
        import sys
        
        # Use Python to run appium to avoid shell issues (for .js files)
        # For .cmd files, invoke directly without sys.executable
        if appium_cmd.endswith('.cmd'):
            process = subprocess.Popen(
                [appium_cmd, "--port", str(port)],
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
                creationflags=subprocess.CREATE_NEW_PROCESS_GROUP,
            )
        else:
            process = subprocess.Popen(
                [sys.executable, appium_cmd, "--port", str(port)],
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
                creationflags=subprocess.CREATE_NEW_PROCESS_GROUP,
            )
        
        # Wait for Appium server to start
        logger.info(f"Waiting for Appium server to start (up to 30 seconds)...")
        max_wait = 30
        wait_interval = 2
        elapsed = 0
        
        while elapsed < max_wait:
            time.sleep(wait_interval)
            elapsed += wait_interval
            if _is_appium_server_running(server_url):
                logger.info(f"Appium server started successfully at {server_url}")
                return
        
        # If we get here, Appium may not have started
        logger.warning(f"Appium server may not have started after {max_wait} seconds")
        logger.warning(f"Please start Appium manually: appium --port {port}")
        
        # Check if the process is still running
        if process.poll() is None:
            logger.info(f"Appium process is running (PID: {process.pid})")
        else:
            stdout, stderr = process.communicate()
            logger.error(f"Appium process exited. Stderr: {stderr.decode('utf-8', errors='ignore')}")
        
    except Exception as e:
        logger.warning(f"Failed to start Appium server automatically: {str(e)}")
        logger.warning("Please start Appium manually: appium --port 4723")


def _wait_for_appium_server(server_url, logger, timeout=30):
    """
    Wait for Appium server to be ready.
    
    Args:
        server_url: Appium server URL (e.g., http://127.0.0.1:4723)
        logger: Logger instance for logging messages
        timeout: Maximum time to wait in seconds (default: 30)
    
    Returns:
        bool: True if server is ready, False otherwise
    """
    import requests
    wait_interval = 2
    elapsed = 0
    
    while elapsed < timeout:
        try:
            response = requests.get(server_url, timeout=5)
            if response.status_code == 200:
                logger.info(f"Appium server is ready at {server_url}")
                return True
        except requests.exceptions.RequestException:
            pass
        except Exception:
            pass
        
        time.sleep(wait_interval)
        elapsed += wait_interval
    
    logger.error(f"Appium server did not become ready within {timeout} seconds")
    return False

# =============================================================================
# Pytest Command-line Options
# =============================================================================


def pytest_addoption(parser):
    """Add custom command-line options for platform and device selection."""
    # Platform selection (android or ios)
    parser.addoption(
        "--platform",
        action="store",
        default="android" if _ENV_AVAILABLE and _settings else "android",
        choices=["android", "ios"],
        help="Mobile platform: android or ios",
    )

    # Device/Appium server options
    parser.addoption(
        "--device",
        action="store",
        default=None,
        help="Device UDID for Appium",
    )
    parser.addoption(
        "--appium-server",
        action="store",
        default=None,
        help="Appium server URL (overrides .env/ADO settings)",
    )

    # Android emulator options
    parser.addoption(
        "--emulator-mode",
        action="store",
        default="head" if _ENV_AVAILABLE and _settings else "head",
        choices=["head", "headless"],
        help="Android emulator mode: head or headless",
    )
    parser.addoption(
        "--avd",
        action="store",
        default=None,
        help="Android AVD name (overrides .env/ADO settings)",
    )

    # iOS simulator option
    parser.addoption(
        "--simulator",
        action="store",
        default="iPhone 14",
        help="iOS Simulator name (e.g., iPhone 14)",
    )

    # App path options
    parser.addoption(
        "--android-app",
        action="store",
        default=None,
        help="Custom Android APK path",
    )
    parser.addoption(
        "--ios-app",
        action="store",
        default=None,
        help="Custom iOS IPA path",
    )

    # Environment override
    parser.addoption(
        "--env",
        action="store",
        default=None,
        choices=["local", "dev", "qa", "uat", "prod"],
        help="Override environment setting",
    )

    # Skip driver creation for API-only tests
    parser.addoption(
        "--skip-driver",
        action="store_true",
        default=False,
        help="Skip driver creation for API-only tests",
    )


# =============================================================================
# Pytest Fixtures
# =============================================================================


@pytest.fixture(scope="session")
def settings(request):
    """
    Session-scoped fixture providing configuration settings.

    Returns a Config instance with environment-aware configuration.
    """
    if not _ENV_AVAILABLE or _settings is None:
        # Fallback to basic config if env_loader not available
        return Config()

    # Check for environment override from command line
    env_override = request.config.getoption("--env")
    if env_override:
        # Set the environment variable to override
        os.environ["ENVIRONMENT"] = env_override

    return _settings


@pytest.fixture(scope="session")
def caps(request, settings):
    """
    Session-scoped fixture providing capabilities factory.

    Returns a Capabilities instance for generating platform-specific capabilities.
    """
    if not _ENV_AVAILABLE or _capabilities is None:
        return Capabilities(settings)

    return _capabilities


@pytest.fixture(scope="session")
def platform(request, settings):
    """
    Session-scoped fixture providing the selected platform.

    Returns:
        str: 'android' or 'ios'
    """
    platform = request.config.getoption("--platform")

    # If --env is specified, validate platform matches environment
    env = settings.environment if settings else "local"
    # No platform restriction based on environment - user can choose either

    return platform


@pytest.fixture(scope="session")
def appium_server(request, settings, platform):
    """
    Session-scoped fixture providing the Appium server URL.

    Priority:
      1. --appium-server command line option
      2. Azure DevOps / OS environment variable
      3. .env file value
      4. Default value
    """
    # Check for command line override
    server = request.config.getoption("--appium-server")
    if server:
        return server

    # Get from settings based on platform
    if settings:
        if platform == "android":
            return settings.get_android_server_url()
        else:
            return settings.get_ios_server_url()

    # Fallback
    return "http://127.0.0.1:4723"


@pytest.fixture(scope="session")
def config(request, platform, appium_server, settings):
    """
    Session-scoped fixture providing combined test configuration.

    Returns a dictionary with all test configuration values.
    """
    platform = request.config.getoption("--platform")
    device = request.config.getoption("--device")
    emulator_mode = request.config.getoption("--emulator-mode")
    avd = request.config.getoption("--avd")
    simulator = request.config.getoption("--simulator")

    return {
        "platform": platform,
        "device": device,
        "appium_server": appium_server,
        "emulator_mode": emulator_mode,
        "avd": avd,
        "simulator": simulator,
        "timeout": settings.get_timeout() if settings else 30,
        "android_app": request.config.getoption("--android-app"),
        "ios_app": request.config.getoption("--ios-app"),
    }


@pytest.fixture(scope="function")
def driver(request, config, caps):
    """
    Function-scoped fixture providing an Appium driver instance.

    Creates a driver for the specified platform and tears it down after the test.
    Captures screenshot on test failure for reporting.
    Automatically starts Android emulator if not already running.

    Yields:
        webdriver: Appium WebDriver instance
    """
    driver_instance = None
    logger = setup_logger(__name__)
    test_name = request.node.name
    platform = config["platform"]
    app_path = None

    # Determine app path based on platform
    if platform == "android":
        app_path = config.get("android_app")
    elif platform == "ios":
        app_path = config.get("ios_app")

    # Get capabilities - pass emulator_mode for Android to set isHeadless capability
    emulator_mode = config.get("emulator_mode") if platform == "android" else None
    try:
        capabilities = caps.get_capabilities(platform, app_path, emulator_mode=emulator_mode)
    except Exception as e:
        logger.warning(f"Could not get capabilities for {platform}: {str(e)}")
        # Use DeviceManager as fallback
        device_manager = DeviceManager()
        capabilities = device_manager.get_capabilities(
            platform,
            config.get("device"),
            config.get("emulator_mode"),
            config.get("avd"),
            config.get("simulator"),
        )

    # Auto-start Android emulator if not running
    if platform == "android":
        _start_android_emulator_if_needed(logger)

    # Auto-start Appium server if not running
    _start_appium_server_if_needed(config["appium_server"], logger)

    # Wait for Appium server to be ready
    if not _wait_for_appium_server(config["appium_server"], logger, timeout=30):
        error_msg = f"Appium server is not ready at {config['appium_server']}. Ensure Appium server is started and emulator is running."
        logger.error(error_msg)
        pytest.fail(error_msg)

    try:
        # Create driver with retry logic for emulator startup
        driver_instance = None
        max_retries = 3
        retry_delay = 5  # seconds
        for attempt in range(max_retries):
            try:
                driver_instance = DriverFactory.create_driver(config["appium_server"], capabilities)
                logger.info(f"Driver created for {platform} - Session ID: {driver_instance.session_id}")
                break
            except Exception as e:
                if attempt < max_retries - 1:
                    logger.warning(f"Attempt {attempt + 1}/{max_retries} failed to create driver: {str(e)}. Retrying in {retry_delay}s...")
                    # Try to start emulator and Appium again on retry
                    if platform == "android":
                        _start_android_emulator_if_needed(logger)
                    _start_appium_server_if_needed(config["appium_server"], logger)
                    time.sleep(retry_delay)
                else:
                    raise
        
        yield driver_instance
    except Exception as e:
        # Raise error when Appium is not available - tests should fail if emulator/Appium not running
        driver_instance = None
        error_msg = f"Could not connect to Appium server for {platform}: {str(e)}. Ensure Appium server is started and emulator is running."
        logger.error(error_msg)
        pytest.fail(error_msg)
    finally:
        if driver_instance is not None:
            try:
                driver_instance.quit()
                logger.info(f"Driver quit for {platform} - Session ID: {driver_instance.session_id}")
            except Exception:
                pass


# =============================================================================
# Pytest Test Generation Hooks
# =============================================================================


def pytest_generate_tests(metafunc):
    """
    Generate test parametrization based on platform.

    If the test uses 'test_data' fixture, parametrize based on the platform.
    """
    if "test_data" in metafunc.fixturenames:
        # Get platform from markers or command line default
        platform = "android"  # default

        # Check if tests have platform marker
        test_marker = metafunc.definition.get_closest_marker("platform")
        if test_marker:
            platform = test_marker.args[0] if test_marker.args else platform
        else:
            # Use command line --platform option
            platform = metafunc.config.getoption("--platform", default="android")

        # Load data for the platform
        data_key = f"{platform}_tests"
        data = DataLoader().load().get(data_key, [])
        if not data:
            # Fallback to android_tests if platform-specific data not found
            data = DataLoader().load().get("android_tests", [])
        metafunc.parametrize("test_data", data)


# =============================================================================
# Pytest Hooks for Screenshot Capture
# =============================================================================


@pytest.hookimpl(hookwrapper=True)
def pytest_runtest_makereport(item, call):
    """
    Hook to capture screenshots on test failure.

    Captures screenshots during:
    - Setup phase
    - Call phase
    - Teardown phase (on failure only)
    """
    outcome = yield
    report = outcome.get_result()

    driver = item.funcargs.get("driver", None)
    test_name = item.name

    # Capture screenshot during setup phase
    if report.when == "setup":
        if driver and hasattr(driver, "save_screenshot"):
            screenshot_file = os.path.join(BASE_DIR, "screenshots", f"{test_name}_setup.png")
            try:
                take_screenshot(driver, screenshot_file)
                if os.path.exists(screenshot_file) and os.path.getsize(screenshot_file) > 0:
                    allure.attach.file(
                        screenshot_file,
                        name=f"screenshot-setup-{test_name}",
                        attachment_type=allure.attachment_type.PNG,
                    )
            except Exception as e:
                logger = setup_logger(__name__)
                logger.warning(f"Failed to capture setup screenshot for {test_name}: {str(e)}")

    # Capture screenshot during call phase
    if report.when == "call":
        if driver and hasattr(driver, "save_screenshot"):
            screenshot_file = os.path.join(BASE_DIR, "screenshots", f"{test_name}_call.png")
            try:
                take_screenshot(driver, screenshot_file)
                if os.path.exists(screenshot_file) and os.path.getsize(screenshot_file) > 0:
                    allure.attach.file(
                        screenshot_file,
                        name=f"screenshot-call-{test_name}",
                        attachment_type=allure.attachment_type.PNG,
                    )
            except Exception as e:
                logger = setup_logger(__name__)
                logger.warning(f"Failed to capture call screenshot for {test_name}: {str(e)}")

    # Capture screenshot during teardown phase on failure
    if report.when == "teardown":
        if report.failed:
            if driver and hasattr(driver, "save_screenshot"):
                screenshot_file = os.path.join(BASE_DIR, "screenshots", f"{test_name}_failure.png")
                try:
                    take_screenshot(driver, screenshot_file)
                    if os.path.exists(screenshot_file) and os.path.getsize(screenshot_file) > 0:
                        allure.attach.file(
                            screenshot_file,
                            name=f"screenshot-failure-{test_name}",
                            attachment_type=allure.attachment_type.PNG,
                        )
                except Exception as e:
                    logger = setup_logger(__name__)
                    logger.warning(f"Failed to capture failure screenshot for {test_name}: {str(e)}")


# =============================================================================
# Automatic Screenshot Capture at Each Allure Step
# =============================================================================

# Global variables for storing test context
_current_driver = None
_current_test_name = None


def _capture_screenshot_for_step(step_name):
    """Capture a screenshot for the given step name and attach to allure report."""
    global _current_driver, _current_test_name

    if _current_driver is None:
        return

    try:
        if not hasattr(_current_driver, "save_screenshot"):
            return

        screenshot_dir = os.path.join(ROOT_DIR, "screenshots")
        os.makedirs(screenshot_dir, exist_ok=True)
        safe_name = step_name.replace(" ", "_").replace("/", "_").replace("\\", "_")
        screenshot_file = os.path.join(screenshot_dir, f"{_current_test_name}_{safe_name}.png")
        take_screenshot(_current_driver, screenshot_file)
        if os.path.exists(screenshot_file) and os.path.getsize(screenshot_file) > 0:
            allure.attach.file(
                screenshot_file,
                name=f"screenshot-{step_name}",
                attachment_type=allure.attachment_type.PNG,
            )
    except Exception as e:
        logger.warning(f"Failed to capture screenshot for step '{step_name}': {str(e)}")


class _PatchedStepResult:
    """Wrapper around allure.StepContext that captures screenshots at each step."""

    def __init__(self, step_context, title):
        self._step_context = step_context
        self._title = title

    def __enter__(self):
        # Capture screenshot after entering the step
        if self._title:
            _capture_screenshot_for_step(f"enter_{self._title}")
        return self._step_context.__enter__()

    def __exit__(self, exc_type, exc_value, traceback):
        # Capture screenshot after exiting the step
        if self._title:
            _capture_screenshot_for_step(f"exit_{self._title}")
        return self._step_context.__exit__(exc_type, exc_value, traceback)

    def __call__(self, *args, **kwargs):
        # Delegate any other calls to the original StepContext
        return self._step_context(*args, **kwargs)


def _patched_step(title=None, **kwargs):
    """Patched version of allure.step that captures screenshots at each step."""
    global _current_driver, _current_test_name

    # Capture screenshot before entering the step
    if title:
        _capture_screenshot_for_step(f"before_{title}")

    # Call the original allure.step to get the StepContext
    result = _original_step(title=title, **kwargs)

    # Wrap the StepContext to capture screenshots inside and after the step
    return _PatchedStepResult(result, title)


def _original_step(title=None, **kwargs):
    """Original allure.step function (before patching)."""
    import allure
    return allure.step(title, **kwargs)


def _patch_allure_step():
    """Patch allure.step to capture screenshots at each step."""
    global _original_step
    import allure
    _original_step = allure.step
    allure.step = _patched_step


def _unpatch_allure_step():
    """Restore the original allure.step."""
    import allure
    allure.step = _original_step


@pytest.fixture(autouse=True)
def auto_step_screenshot(request):
    """
    Automatically capture screenshots at each allure step.

    This fixture patches allure.step to capture screenshots automatically
    at each step entry and exit, so you don't need to add manual screenshot
    code in your test scripts. Only patches when a driver is available.
    """
    global _current_driver, _current_test_name

    # Get the driver from the test's fixtures if available
    # In pytest 8+, funcargs is deprecated - use _fixture_defs to check
    _current_driver = request.node.funcargs.get("driver", None)
    _current_test_name = request.node.name

    # Only patch allure.step if we have a driver
    if _current_driver is not None:
        # Patch allure.step
        _patch_allure_step()

    yield

    # Restore original allure.step (only if we patched it)
    if _current_driver is not None:
        _unpatch_allure_step()
