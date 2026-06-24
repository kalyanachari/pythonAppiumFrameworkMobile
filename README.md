# Mobile App Automation Framework

A production-grade mobile app automation framework for Android (UiAutomator2) and iOS (XCUITest) using Python, Pytest, and Appium.

## Features

- **Multi-Platform**: Android (UiAutomator2) and iOS (XCUITest) support
- **Multi-Environment**: DEV, QA, UAT, PROD environment profiles
- **Secure Credentials**: Environment variables with Azure DevOps Pipeline Variable integration
- **CI/CD Ready**: Azure DevOps pipeline with parallel Android/iOS test execution
- **Rich Reporting**: Allure reports, JUnit XML, HTML reports, and screenshot capture
- **Parallel Execution**: pytest-xdist support for parallel test execution

## Project Structure

```
MobileAutomation/
├── azure-pipelines.yml          # Azure DevOps CI/CD pipeline
├── conftest.py                  # Pytest fixtures and configuration
├── pytest.ini                   # Pytest configuration
├── requirements.txt             # Python dependencies
├── .env                         # Local environment variables (NEVER commit)
├── .env.example                 # Example environment variables
├── .gitignore                   # Git ignore rules
├── config/
│   ├── __init__.py
│   ├── config.yaml              # YAML configuration
│   ├── env_loader.py            # Environment variable loader with ADO support
│   ├── settings.py              # Multi-platform, multi-environment settings
│   └── capabilities.py          # Appium capabilities provider
├── devices/
│   └── devices.yaml             # Device configuration
├── mobileApp/
│   └── Aikya_build_12.apk       # Android APK
├── pages/
│   ├── __init__.py
│   ├── base_page.py             # Base page object
│   └── home_page.py             # Home page object
├── reports/
│   └── allure-results/          # Allure test results
├── screenshots/                 # Test screenshots
├── tests/
│   ├── __init__.py
│   ├── conftest.py              # Test-specific fixtures
│   ├── test_app_launch.py       # Sample test
│   └── data/
│       └── test_data.yaml       # Test data
└── utils/
    ├── __init__.py
    ├── common.py                # Utility functions
    ├── config_loader.py         # YAML config loader
    ├── data_generator.py        # Test data generator
    ├── data_loader.py           # Test data loader
    ├── device_manager.py        # Device management
    ├── driver_factory.py        # Appium driver factory
    └── logger.py                # Logging configuration
```

## Quick Start

### 1. Install Dependencies

```bash
pip install -r requirements.txt
```

### 2. Configure Environment Variables

Copy the example file and configure for local execution:

```bash
cp .env.example .env
```

Edit `.env` with your actual values:

```bash
# Android Appium Configuration
ANDROID_APPIUM_SERVER_URL=http://127.0.0.1:4723
ANDROID_DEVICE_NAME=Android Emulator
ANDROID_PLATFORM_VERSION=13.0
ANDROID_UDID=emulator-5554
ANDROID_APP_PACKAGE=com.aikya.app
ANDROID_APP_ACTIVITY=.MainActivity

# iOS Appium Configuration
IOS_APPIUM_SERVER_URL=http://127.0.0.1:4723
IOS_DEVICE_NAME=iPhone 14
IOS_PLATFORM_VERSION=17.0
IOS_UDID=auto
IOS_BUNDLE_ID=com.aikya.app

```

### 3. Start Appium Server

Before running tests, you need to start the Appium server. You have two options:

#### Option A: Use the PowerShell Script (Recommended for Windows)

```powershell
# Start Appium server on default port 4723
.\start_appium_server.ps1

# Start Appium server on a custom port
.\start_appium_server.ps1 -Port 4724
```

#### Option B: Start Manually

```bash
# Start Appium server
appium --port 4723
```

You should see:

```
Appium REST http interface listener started on 127.0.0.1:4723
```

**Note:** The framework also supports automatic Appium server startup. If the server is not running when tests execute, it will attempt to start it automatically. However, it's recommended to start it manually first to ensure it's working correctly.

### 4. Run Tests

#### Command Line Options

| Option               | Description                                | Example                                    |
|----------------------|--------------------------------------------|--------------------------------------------|
| `--platform`         | Platform: android or ios                   | `--platform android`                       |
| `--appium-server`    | Appium server URL (overrides .env/ADO)     | `--appium-server http://192.168.1.100:4723`|
| `--device`           | Device UDID for Appium                     | `--device emulator-5554`                   |
| `--env`              | Environment: local, dev, qa, uat, prod     | `--env qa`                                 |
| `--android-app`      | Custom Android APK path                    | `--android-app /path/to/app.apk`           |
| `--ios-app`          | Custom iOS IPA path                        | `--ios-app /path/to/app.ipa`               |
| `--avd`              | Android AVD name                           | `--avd Galaxy_Nexus_API_34`                |
| `--simulator`        | iOS Simulator name                         | `--simulator iPhone 14`                    |

#### Running Android Tests

```bash
# Run Android tests locally
pytest tests/ --platform android

# Run Android tests with custom Appium server
pytest tests/ --platform android --appium-server http://192.168.1.100:4723

# Run Android tests with custom device
pytest tests/ --platform android --device emulator-5554

# Run Android tests with custom environment
pytest tests/ --platform android --env qa

# Run Android tests with parallel execution (2 workers)
pytest tests/ --platform android -n 2

# Run Android tests with Allure report
pytest tests/ --platform android --alluredir=reports/allure-results

# Run Android tests with JUnit XML report
pytest tests/ --platform android --junitxml=reports/junit.xml

# Run Android tests with HTML report
pytest tests/ --platform android --html=reports/report.html --self-contained-html

# Run Android tests with verbose output
pytest tests/ --platform android -v
```

#### Running iOS Tests

```bash
# Run iOS tests locally
pytest tests/ --platform ios

# Run iOS tests with custom Appium server
pytest tests/ --platform ios --appium-server http://192.168.1.100:4723

# Run iOS tests with custom device
pytest tests/ --platform ios --device 1a2b3c4d5e6f

# Run iOS tests with custom environment
pytest tests/ --platform ios --env qa

# Run iOS tests with custom simulator
pytest tests/ --platform ios --simulator "iPhone 14"

# Run iOS tests with custom IPA path
pytest tests/ --platform ios --ios-app /path/to/app.ipa

# Run iOS tests with Allure report
pytest tests/ --platform ios --alluredir=reports/allure-results

# Run iOS tests with JUnit XML report
pytest tests/ --platform ios --junitxml=reports/junit.xml
```

#### Running Both Android and iOS Tests Together

```bash
# Run all tests (both platforms) - tests marked with @pytest.mark.android or @pytest.mark.ios will run on their respective platforms
pytest tests/ -v

# Run specific test file for both platforms (requires two separate runs)
pytest tests/test_app_launch.py --platform android -v
pytest tests/test_app_launch.py --platform ios -v

# Run tests with specific markers
pytest tests/ -m android --platform android -v
pytest tests/ -m ios --platform ios -v
```

## Environment Variables

### Android Configuration

| Variable                    | Description                          | Default                     |
|-----------------------------|--------------------------------------|-----------------------------|
| ANDROID_APPIUM_SERVER_URL   | Appium server URL                    | http://127.0.0.1:4723       |
| ANDROID_DEVICE_NAME         | Device name                          | Android Emulator            |
| ANDROID_PLATFORM_VERSION    | Android OS version                   | 13.0                        |
| ANDROID_UDID                | Device UDID                          | emulator-5554               |
| ANDROID_APP_PACKAGE         | Android app package name             | com.example.app             |
| ANDROID_APP_ACTIVITY        | Android main activity                | .MainActivity               |

### iOS Configuration

| Variable                    | Description                          | Default                     |
|-----------------------------|--------------------------------------|-----------------------------|
| IOS_APPIUM_SERVER_URL       | Appium server URL                    | http://127.0.0.1:4723       |
| IOS_DEVICE_NAME             | Device name                          | iPhone 14                   |
| IOS_PLATFORM_VERSION        | iOS version                          | 17.0                        |
| IOS_UDID                    | Device UDID                          | auto                        |
| IOS_BUNDLE_ID               | iOS app bundle ID                    | com.example.app             |

### Environment

| Variable    | Valid Values                     | Default |
|-------------|----------------------------------|---------|
| ENVIRONMENT | local, dev, qa, uat, prod       | local   |

## Azure DevOps Pipeline Setup

### 1. Create Variable Groups

In Azure DevOps, create the following Variable Groups:

**MOBILE_AUTOMATION_CREDENTIALS** (Secrets):
- ANDROID_PASSWORD
- IOS_PASSWORD

**MOBILE_AUTOMATION_ANDROID**:
- ANDROID_APPIUM_SERVER_URL
- ANDROID_DEVICE_NAME
- ANDROID_PLATFORM_VERSION
- ANDROID_UDID
- ANDROID_APP_PACKAGE
- ANDROID_APP_ACTIVITY

**MOBILE_AUTOMATION_IOS**:
- IOS_APPIUM_SERVER_URL
- IOS_DEVICE_NAME
- IOS_PLATFORM_VERSION
- IOS_UDID
- IOS_BUNDLE_ID

### 2. Link Variable Groups to Pipeline

1. Go to Pipeline → Library → Variable Groups
2. Click "Link Variable Group" for each group
3. Grant permissions if required

### 3. Run the Pipeline

The pipeline is configured to run on pushes to `main` and `develop` branches, and also nightly at 2 AM UTC on weekdays.

### 4. Pipeline Structure

The pipeline has two separate jobs for Android and iOS:

| Job              | Agent          | Description                        |
|------------------|----------------|------------------------------------|
| `AndroidTests`   | `ubuntu-latest`| Runs Android UI tests              |
| `iOSTests`       | `macos-latest` | Runs iOS UI tests (macOS required) |

### 5. Pipeline Variables Setup

Create these Variable Groups in Azure DevOps (Pipeline → Library → Variable Groups):

**MOBILE_AUTOMATION_CREDENTIALS** (Secret - allow access for all pipelines):
| Variable                  | Description              |
|---------------------------|--------------------------|
| ANDROID_TEST_USERNAME     | Android test username    |
| ANDROID_TEST_PASSWORD     | Android test password    |
| IOS_TEST_USERNAME         | iOS test username        |
| IOS_TEST_PASSWORD         | iOS test password        |

**MOBILE_AUTOMATION_ANDROID** (Non-secret):
| Variable                  | Description              | Example                     |
|---------------------------|--------------------------|-----------------------------|
| ANDROID_APPIUM_SERVER_URL | Appium server URL        | http://192.168.1.100:4723   |
| ANDROID_DEVICE_NAME       | Device name              | Android Emulator            |
| ANDROID_PLATFORM_VERSION  | Android version          | 13.0                        |
| ANDROID_UDID              | Device UDID              | emulator-5554               |
| ANDROID_APP_PACKAGE       | App package name         | com.aikya.app               |
| ANDROID_APP_ACTIVITY      | Main activity            | .MainActivity               |

**MOBILE_AUTOMATION_IOS** (Non-secret):
| Variable                | Description              | Example                     |
|-------------------------|--------------------------|-----------------------------|
| IOS_APPIUM_SERVER_URL   | Appium server URL        | http://192.168.1.100:4723   |
| IOS_DEVICE_NAME         | Device name              | iPhone 14                   |
| IOS_PLATFORM_VERSION    | iOS version              | 17.0                        |
| IOS_UDID                | Device UDID              | auto                        |
| IOS_BUNDLE_ID           | App bundle ID            | com.aikya.app               |

### 6. Pipeline Triggers

The pipeline can be triggered in three ways:

| Trigger Type | Configuration | Description |
|--------------|---------------|-------------|
| Manual | Azure DevOps UI | Click "Run" on pipeline |
| Branch Push | `trigger: branches: include: [main, develop]` | Runs on push to main/develop |
| Scheduled | `schedules: cron: '0 2 * * 1-5'` | Runs nightly at 2 AM UTC (weekdays) |

### 7. Pipeline Maintenance Checklist

- [ ] **Update Appium Server URL**: Change `ANDROID_APPIUM_SERVER_URL` and `IOS_APPIUM_SERVER_URL` in Variable Groups when Appium server changes
- [ ] **Update Device UDIDs**: Update `ANDROID_UDID` and `IOS_UDID` when devices are replaced
- [ ] **Update App Versions**: Update APK/IPA paths when app versions change
- [ ] **Rotate Credentials**: Rotate `ANDROID_PASSWORD` and `IOS_PASSWORD` every 90 days
- [ ] **Update Python Version**: Update `PYTHON_VERSION` variable in `azure-pipelines.yml` when Python version changes
- [ ] **Update Dependencies**: Update `requirements.txt` and commit changes to trigger pipeline
- [ ] **Review Pipeline Logs**: Check pipeline logs for failures and update locators/locators as needed
- [ ] **Update Allure Reports**: Run `allure serve reports/allure-results` locally to view detailed reports

### 8. Debugging Pipeline Failures

```bash
# Run locally to debug Android tests
pytest tests/ --platform android -v --alluredir=reports/allure-results

# Run locally to debug iOS tests
pytest tests/ --platform ios -v --alluredir=reports/allure-results

# View Allure report locally
allure serve reports/allure-results
```

## Security Best Practices

### 1. Never Commit Sensitive Data

The `.gitignore` file includes:
- `.env` and all `*.env` files
- `secrets.json`, `credentials.json`
- Certificate files (`.pem`, `.p12`, `.keystore`, etc.)

### 2. Never Log Sensitive Values

The `EnvLoader` class tracks sensitive keys and never logs:
- Passwords (ANDROID_PASSWORD, IOS_PASSWORD)

### 3. Use Azure DevOps Variable Groups

For CI/CD, store all sensitive credentials in Azure DevOps Variable Groups. The pipeline passes them as environment variables, which override the `.env` values.

### 4. Rotate Credentials Regularly

Implement a process to rotate passwords regularly.

## Environment Profiles

Each environment has different settings for timeout and implicit wait:

| Setting     | local | dev | qa | uat | prod |
|-------------|-------|-----|----|-----|------|
| timeout     | 30    | 30  | 60 | 60  | 90   |
| implicit_wait| 15   | 15  | 20 | 20  | 25   |

## Pytest Command Examples

```bash
# Run all Android tests
pytest tests/ --platform android

# Run all iOS tests
pytest tests/ --platform ios

# Run with parallel execution (2 workers)
pytest tests/ --platform android -n 2

# Run with specific Appium server
pytest tests/ --platform android --appium-server http://192.168.1.100:4723

# Run with custom device UDID
pytest tests/ --platform android --device emulator-5554

# Run with custom Android APK path
pytest tests/ --platform android --android-app /path/to/app.apk

# Run with custom iOS IPA path
pytest tests/ --platform ios --ios-app /path/to/app.ipa

# Run with custom environment
pytest tests/ --platform android --env qa

# Run with Allure report
pytest tests/ --platform android --alluredir=reports/allure-results

# Run with JUnit XML report
pytest tests/ --platform android --junitxml=reports/junit.xml

# Run with HTML report
pytest tests/ --platform android --html=reports/report.html --self-contained-html

# Run with verbose output
pytest tests/ --platform android -v

# Run with specific test file
pytest tests/test_app_launch.py --platform android

# Run with specific test class
pytest tests/test_app_launch.py::TestClass --platform android

# Run with specific test method
pytest tests/test_app_launch.py::TestClass::test_method --platform android

# Run with markers
pytest tests/ -m android --platform android
pytest tests/ -m ios --platform ios

# Run with fail-fast
pytest tests/ --platform android --tb=short
```

## Pytest Markers

| Marker    | Description                    |
|-----------|--------------------------------|
| android   | Mark test as Android-only      |
| ios       | Mark test as iOS-only          |

## Allure Report

Generate and view Allure reports:

```bash
# Generate Allure report
pytest tests/ --platform android --alluredir=reports/allure-results

# View report (requires Allure CLI)
allure serve reports/allure-results
```

## Configuration Classes

### Config (config/settings.py)

```python
from config.settings import Config

config = Config()

# Get platform-specific capabilities
android_caps = config.get_android_capabilities()
ios_caps = config.get_ios_capabilities()

# Get server URLs
android_server = config.get_android_server_url()
ios_server = config.get_ios_server_url()

# Get app paths
android_app = config.get_android_app_path()
ios_app = config.get_ios_app_path()

# Get environment settings
timeout = config.get_timeout()
implicit_wait = config.get_implicit_wait()
```

### Capabilities (config/capabilities.py)

```python
from config.capabilities import Capabilities

caps = Capabilities()

# Get capabilities for a platform
android_caps = caps.get_android_capabilities()
ios_caps = caps.get_ios_capabilities()
platform_caps = caps.get_capabilities("android")

# Get server URL for a platform
server_url = caps.get_server_url("android")

# Get app path for a platform
app_path = caps.get_app_path("ios")

# Get all config info
all_info = caps.get_all()
```

### EnvLoader (config/env_loader.py)

```python
from config.env_loader import EnvLoader

env = EnvLoader()

# Get any environment variable
app_package = env.get("ANDROID_APP_PACKAGE")
server_url = env.get("ANDROID_APPIUM_SERVER_URL")

# Check if running in Azure DevOps
is_ado = env.is_azure_devops()

# Check if a key is sensitive
is_sensitive = env.is_sensitive("ANDROID_PASSWORD")

# Get platform config
android_config = env.get_android_config()
ios_config = env.get_ios_config()

# Get app path for a platform
app_path = env.get_app_path("android")

# Log non-sensitive info
env.log_info(logger)
```

## License

[Your License]

## Contributors

[Your Contributors]
