# Running Tests with Visual App Display

## Quick Start (Automated)

Run the PowerShell script to automatically set up emulator, install APK, start Appium, and run tests:

```powershell
.\run_tests_with_app.ps1
```

---

## Manual Step-by-Step (Recommended for First Time)

### Step 1: Set up Android SDK paths

Use the `ANDROID_HOME` environment variable (do not hardcode paths):

```powershell
$env:ANDROID_HOME = "C:\Users\kalyanachari.s\AppData\Local\Android\Sdk"
$env:PATH += ";$env:ANDROID_HOME\platform-tools;$env:ANDROID_HOME\emulator"
```

> **Note for CI/CD (Azure DevOps):** Set `ANDROID_HOME` in your pipeline variables or use the [Android Studio Installer task](https://learn.microsoft.com/azure/devops/pipelines/tasks/reference/android-studio-installer-v1).

### Step 2: Start the Android Emulator (Terminal 1)

```powershell
$env:ANDROID_HOME = "C:\Users\kalyanachari.s\AppData\Local\Android\Sdk"
& "$env:ANDROID_HOME\emulator\emulator.exe" -avd Galaxy_Nexus_API_34 -no-snapshot -no-audio -wipe-data
```

**Wait 2-3 minutes** for the emulator to fully boot. You should see an Android phone screen appear.

### Step 3: Verify emulator is ready (Terminal 2)

```powershell
$env:ANDROID_HOME = "C:\Users\kalyanachari.s\AppData\Local\Android\Sdk"
& "$env:ANDROID_HOME\platform-tools\adb.exe" devices
```

Expected output:

```
List of devices attached
emulator-5554   device
```

(Should say `device`, not `offline`)

### Step 4: Install APK on emulator (Terminal 2)

Use a relative path to the APK file (works in CI/CD):

```powershell
$env:ANDROID_HOME = "C:\Users\kalyanachari.s\AppData\Local\Android\Sdk"
& "$env:ANDROID_HOME\platform-tools\adb.exe" -s emulator-5554 install -r "Aikya_build_12.apk"
```

You should see: `Success`

> **Note for CI/CD:** Ensure the APK file is copied to the working directory before running this command. Use the `Copy Files` task in Azure Pipelines.

### Step 5: Start Appium Server (Terminal 3)

```powershell
appium --port 4723
```

You should see:

```
Appium REST http interface listener started on 127.0.0.1:4723
```

### Step 6: Run Tests (Terminal 4)

Use the project directory variable instead of hardcoded paths:

```powershell
cd $env:BUILD_SOURCESDIRECTORY  # or your project root
python -m pytest tests/test_app_launch.py `
    --platform android `
    --appium-server http://127.0.0.1:4723 `
    --alluredir=reports/allure-results `
    -v -s
```

**Watch the emulator screen** — you will see the Aikya app launch automatically!

---

## Azure DevOps CI/CD Setup

### Recommended Pipeline Configuration

Your [`azure-pipelines.yml`](azure-pipelines.yml) is already configured to run on `ubuntu-latest`. Key points:

1. **Python is installed** via `UsePythonVersion@0` task
2. **Dependencies are installed** via `pip install -r requirements.txt`
3. **Tests run** via `python -m pytest tests --platform android`
4. **Reports are published** via `PublishBuildArtifacts@1`

### For Android Emulator in CI/CD

Add these tasks to your pipeline:

```yaml
- task: AndroidStudio@1
  inputs:
    projectIdPattern: 'emulator*API 34'
    componentSelection: 'any'
    sdkPath: '$(ANDROID_HOME)'

- script: |
    $HOME/android-sdk/emulator/emulator -avd Galaxy_Nexus_API_34 -no-snapshot -no-audio -wipe-data &
    Start-Sleep -Seconds 120
  displayName: 'Start Android Emulator'

- script: |
    adb install -r Aikya_build_12.apk
  displayName: 'Install APK on Emulator'

- script: |
    appium --port 4723 &
    Start-Sleep -Seconds 10
    python -m pytest tests --platform android --appium-server http://127.0.0.1:4723 --alluredir=reports/allure-results
  displayName: 'Run Mobile Tests'
```

---

## Troubleshooting

### Emulator stays "offline"

- Increase wait time in script
- Check that Intel HAXM or other virtualization is enabled
- Try alternative emulator: `Nexus_S_API_34`

### "adb: device not found"

```powershell
& "$env:ANDROID_HOME\platform-tools\adb.exe" kill-server
& "$env:ANDROID_HOME\platform-tools\adb.exe" start-server
```

### APK Installation fails

- Delete emulator data: `adb -s emulator-5554 shell rm -rf /data/app/com.aikya.app*`
- Reinstall: `adb install -r Aikya_build_12.apk`

### Appium can't connect

- Verify Appium is running (check Terminal 3)
- Verify emulator is online: `adb devices`
- Update [config/config.yaml](config/config.yaml) if using different port

### Path errors in CI/CD

- All framework paths now use `BASE_DIR` relative to the project root
- Do not hardcode absolute paths like `C:\Users\...` in your code
- Use relative paths: `os.path.join(BASE_DIR, "reports", "test.log")`

---

## Expected Test Output

```
collected 4 items

tests/test_app_launch.py .s.s                    [100%]

======================== 2 passed, 2 skipped in 11.00 ========================
```

- Passed: framework configuration & data generation
- Skipped: Appium connection (will pass when server is running)

**When Appium is running**, all 4 tests pass and the app visually launches on the emulator!

---

## Next Steps

1. **Automate with your own page objects**: Add more [pages/](pages/) for your app workflows
2. **Write real test scenarios**: [tests/test_app_launch.py](tests/test_app_launch.py)
3. **Generate reports**: `allure serve reports/allure-results`
4. **Run on real device**: Update `config/config.yaml` with device UDID
5. **Parallel execution**: `pytest -n auto tests/`
