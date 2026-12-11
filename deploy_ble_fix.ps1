#!/usr/bin/env pwsh
<#
.SYNOPSIS
    Quick Deploy and Test BLE Fix
    
.DESCRIPTION
    This script:
    1. Deploys the fixed gatt_server.py to Pi
    2. Stops the old server
    3. Starts the new server
    4. Waits for it to initialize
    5. Scans from your laptop to verify
    
.EXAMPLE
    .\deploy_ble_fix.ps1
#>

param(
    [switch]$SkipTest
)

$ErrorActionPreference = "Stop"

# Colors for output
$colors = @{
    Success = 'Green'
    Error = 'Red'
    Warning = 'Yellow'
    Info = 'Cyan'
}

function Write-Title {
    param([string]$Text)
    Write-Host ""
    Write-Host "╔════════════════════════════════════════════════════════════╗" -ForegroundColor $colors.Info
    Write-Host "║ $($Text.PadRight(60)) ║" -ForegroundColor $colors.Info
    Write-Host "╚════════════════════════════════════════════════════════════╝" -ForegroundColor $colors.Info
    Write-Host ""
}

function Write-Status {
    param(
        [string]$Text,
        [ValidateSet('Success', 'Error', 'Warning', 'Info')]
        [string]$Type = 'Info'
    )
    $emoji = @{
        Success = '✅'
        Error = '❌'
        Warning = '⚠️'
        Info = 'ℹ️'
    }
    Write-Host "$($emoji[$Type]) $Text" -ForegroundColor $colors[$Type]
}

try {
    Write-Title "POCKETBOT BLE FIX DEPLOYMENT"
    
    # Verify files exist
    Write-Status "Checking files..." -Type Info
    
    if (-not (Test-Path "pocketbot/gatt_server.py")) {
        Write-Status "ERROR: pocketbot/gatt_server.py not found!" -Type Error
        exit 1
    }
    Write-Status "✓ gatt_server.py found" -Type Success
    
    if (-not (Test-Path "pocketbot/ble_scan_test.py")) {
        Write-Status "WARNING: ble_scan_test.py not found (needed for testing)" -Type Warning
    } else {
        Write-Status "✓ ble_scan_test.py found" -Type Success
    }
    
    # Deploy to Pi
    Write-Title "DEPLOYING TO RASPBERRY PI"
    
    Write-Status "Stopping old GATT server on Pi..." -Type Info
    & ssh bob@pocketbot "pkill -f gatt_server.py 2>/dev/null; sleep 1"
    Write-Status "✓ Old server stopped (or was not running)" -Type Success
    
    Write-Status "Copying gatt_server.py to Pi..." -Type Info
    & scp -q pocketbot/gatt_server.py bob@pocketbot:/home/bob/pocketbot/
    Write-Status "✓ File copied" -Type Success
    
    Write-Status "Starting new GATT server..." -Type Info
    & ssh bob@pocketbot "cd /home/bob/pocketbot && /home/bob/pocketbot_venv/bin/python3 gatt_server.py > /tmp/gatt_server.log 2>&1 &"
    
    # Wait for server to start
    Write-Status "Waiting for server to initialize..." -Type Info
    Start-Sleep -Seconds 3
    
    # Verify server is running
    Write-Status "Verifying server is running..." -Type Info
    $ps_output = & ssh bob@pocketbot "ps aux | grep gatt_server.py | grep -v grep"
    
    if ($ps_output) {
        Write-Status "✓ GATT server is running on Pi" -Type Success
    } else {
        Write-Status "ERROR: GATT server failed to start. Check logs:" -Type Error
        & ssh bob@pocketbot "tail -20 /tmp/gatt_server.log"
        exit 1
    }
    
    # Show first few lines of startup
    Write-Status "GATT server startup log:" -Type Info
    & ssh bob@pocketbot "head -30 /tmp/gatt_server.log 2>/dev/null | tail -15"
    
    Write-Title "DEPLOYMENT SUCCESSFUL"
    
    if (-not $SkipTest) {
        Write-Status "Now testing BLE discovery from your laptop..." -Type Info
        Write-Status "This simulates what the Android S22 app will do" -Type Info
        Write-Host ""
        
        # Check if ble_scan_test.py exists
        if (Test-Path "pocketbot/ble_scan_test.py") {
            Write-Status "Running BLE discovery test..." -Type Info
            Write-Host ""
            
            & python pocketbot/ble_scan_test.py
            
            if ($LASTEXITCODE -eq 0) {
                Write-Title "BLE DISCOVERY TEST PASSED"
                Write-Host "✅ Your laptop found Pocketbot!" -ForegroundColor $colors.Success
                Write-Host "✅ Service UUID 0000b000 is properly advertised!" -ForegroundColor $colors.Success
                Write-Host ""
                Write-Host "Next step: Launch Buddy Companion on Samsung S22 and scan for Pocketbot" -ForegroundColor $colors.Info
            }
        } else {
            Write-Status "Skipping test (ble_scan_test.py not found)" -Type Warning
            Write-Status "To test manually, run: python pocketbot/ble_scan_test.py" -Type Info
        }
    }
    
    Write-Title "NEXT STEPS"
    Write-Host "1. Launch Buddy Companion app on Samsung S22" -ForegroundColor $colors.Info
    Write-Host "2. Press 'Scan'" -ForegroundColor $colors.Info
    Write-Host "3. Wait up to 20 seconds" -ForegroundColor $colors.Info
    Write-Host "4. Device 'Pocketbot' should appear in the list" -ForegroundColor $colors.Info
    Write-Host ""
    
} catch {
    Write-Status "Error: $_" -Type Error
    exit 1
}
