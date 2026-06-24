# =============================================================================
# Start Appium Server Script
# =============================================================================
# This script starts the Appium server on the default port (4723).
# Run this script before running tests if the Appium server is not already running.
# =============================================================================

param(
    [string]$Port = "4723",
    [string]$Host = "127.0.0.1",
    [switch]$ShowLog = $false
)

Write-Host "=========================================" -ForegroundColor Cyan
Write-Host "  Appium Server Start Script" -ForegroundColor Cyan
Write-Host "=========================================" -ForegroundColor Cyan
Write-Host ""

# Find Appium executable path
$AppiumPath = $null
$npmBinPaths = @(
    (Join-Path $env:APPDATA "npm"),
    (Join-Path $env:LOCALAPPDATA "Programs\nodejs"),
    (Join-Path $env:PROGRAMFILES "nodejs")
)

foreach ($npmBin in $npmBinPaths) {
    $appiumCmd = Join-Path $npmBin "appium.cmd"
    $appiumJs = Join-Path $npmBin "appium.js"
    
    if (Test-Path $appiumCmd) {
        $AppiumPath = $appiumCmd
        break
    } elseif (Test-Path $appiumJs) {
        $AppiumPath = $appiumJs
        break
    }
}

# Try where command as fallback
if (-not $AppiumPath) {
    try {
        $whereResult = where appium 2>$null
        if ($whereResult) {
            $AppiumPath = $whereResult[0]
        }
    } catch {
        # where command failed
    }
}

if (-not $AppiumPath) {
    Write-Host "ERROR: Appium is not installed or not in PATH." -ForegroundColor Red
    Write-Host "Install Appium globally: npm install -g appium" -ForegroundColor Yellow
    Write-Host "Or use Appium Desktop: https://github.com/appium/appium-desktop" -ForegroundColor Yellow
    exit 1
}

# Check if Appium is installed
try {
    $appiumVersion = & $AppiumPath --version 2>&1
    Write-Host "Appium version: $appiumVersion" -ForegroundColor Green
} catch {
    Write-Host "ERROR: Could not determine Appium version." -ForegroundColor Red
    exit 1
}

Write-Host "Using Appium: $AppiumPath" -ForegroundColor Cyan
Write-Host ""

# Check if Appium server is already running
Write-Host "Checking if Appium server is already running on port $Port..." -ForegroundColor Yellow

$existingProcess = Get-NetTCPConnection -LocalPort $Port -ErrorAction SilentlyContinue | Where-Object { $_.State -eq "Listen" }

if ($existingProcess) {
    Write-Host "Appium server is already running on port $Port (PID: $($existingProcess.OwningProcess))" -ForegroundColor Green
    Write-Host "To start a new instance, stop the existing one first or use a different port." -ForegroundColor Yellow
    exit 0
}

Write-Host "Appium server is not running on port $Port. Starting now..." -ForegroundColor Yellow
Write-Host ""

# Start Appium server
$processArgs = @("--port", $Port, "--address", $Host)

if ($ShowLog) {
    Write-Host "Starting Appium server with log output (Ctrl+C to stop)..." -ForegroundColor Cyan
    Write-Host "=========================================" -ForegroundColor Cyan
    & $AppiumPath --port $Port --address $Host
} else {
    Write-Host "Starting Appium server in background..." -ForegroundColor Cyan
    
    $process = Start-Process -FilePath $AppiumPath -ArgumentList $processArgs -PassThru -NoNewWindow -RedirectStandardOutput "$($env:TEMP)\appium_stdout.log" -RedirectStandardError "$($env:TEMP)\appium_stderr.log"
    
    Write-Host "Appium server started with PID: $($process.Id)" -ForegroundColor Green
    Write-Host "Log files: $($env:TEMP)\appium_stdout.log, $($env:TEMP)\appium_stderr.log" -ForegroundColor Yellow
    Write-Host ""
    
    # Wait for server to start
    Write-Host "Waiting for Appium server to be ready..." -ForegroundColor Yellow
    $maxWait = 30
    $elapsed = 0
    $waitInterval = 2
    
    while ($elapsed -lt $maxWait) {
        Start-Sleep -Seconds $waitInterval
        $elapsed += $waitInterval
        
        try {
            $response = Invoke-WebRequest -Uri "http://127.0.0.1:$Port" -TimeoutSec 5 -ErrorAction SilentlyContinue
            if ($response.StatusCode -eq 200) {
                Write-Host "Appium server is ready at http://127.0.0.1:$Port" -ForegroundColor Green
                break
            }
        } catch {
            # Server not ready yet, continue waiting
        }
        
        Write-Host "Waiting... ($elapsed/$maxWait seconds)" -ForegroundColor Yellow
    }
    
    if ($elapsed -ge $maxWait) {
        Write-Host "WARNING: Appium server may not have started correctly." -ForegroundColor Red
        Write-Host "Check the log files for errors: $($env:TEMP)\appium_stderr.log" -ForegroundColor Yellow
        Write-Host "Or start with --ShowLog to see the output directly." -ForegroundColor Yellow
    }
    
    Write-Host ""
    Write-Host "=========================================" -ForegroundColor Cyan
    Write-Host "  Appium server started successfully!" -ForegroundColor Green
    Write-Host "  URL: http://127.0.0.1:$Port" -ForegroundColor Green
    Write-Host "=========================================" -ForegroundColor Cyan
    Write-Host ""
    Write-Host "You can now run your tests:" -ForegroundColor Cyan
    Write-Host "  pytest tests/ --platform android -v" -ForegroundColor White
    Write-Host ""
    Write-Host "To stop the server, close the PowerShell window or run:" -ForegroundColor Yellow
    Write-Host "  Stop-Process -Id $($process.Id) -Force" -ForegroundColor Yellow
}
