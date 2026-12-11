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
    .\deploy_ble_fix_v2.ps1
#>

param(
    [switch]$SkipTest
)

$ErrorActionPreference = "Stop"

function Write-Title {
    param([string]$Text)
    Write-Host ""
    Write-Host "=================================================="
    Write-Host "  $Text"
    Write-Host "=================================================="
    Write-Host ""
}

function Write-Success {
    param([string]$Text)
    Write-Host "[OK] $Text" -ForegroundColor Green
}

function Write-Error {
    param([string]$Text)
    Write-Host "[ERROR] $Text" -ForegroundColor Red
}

function Write-Warning {
    param([string]$Text)
    Write-Host "[WARN] $Text" -ForegroundColor Yellow
}

function Write-Info {
    param([string]$Text)
    Write-Host "[INFO] $Text" -ForegroundColor Cyan
}

try {
    Write-Title "POCKETBOT BLE FIX DEPLOYMENT"
    
    # Verify files exist
    Write-Info "Checking files..."
    
    if (-not (Test-Path "pocketbot/gatt_server.py")) {
        Write-Error "pocketbot/gatt_server.py not found!"
        exit 1
    }
    Write-Success "gatt_server.py found"
    
    if (-not (Test-Path "pocketbot/ble_scan_test.py")) {
        Write-Warning "ble_scan_test.py not found (needed for testing)"
    } else {
        Write-Success "ble_scan_test.py found"
    }
    
    # Deploy to Pi
    Write-Title "DEPLOYING TO RASPBERRY PI"
    
    Write-Info "Stopping old GATT server on Pi..."
    & ssh bob@pocketbot "pkill -f gatt_server.py 2>/dev/null; sleep 1"
    Write-Success "Old server stopped (or was not running)"
    
    Write-Info "Copying gatt_server.py to Pi..."
    & scp -q pocketbot/gatt_server.py bob@pocketbot:/home/bob/pocketbot/
    Write-Success "File copied"
    
    Write-Info "Starting new GATT server..."
    & ssh bob@pocketbot "cd /home/bob/pocketbot && /home/bob/pocketbot_venv/bin/python3 gatt_server.py > /tmp/gatt_server.log 2>&1 &"
    
    # Wait for server to start
    Write-Info "Waiting for server to initialize..."
    Start-Sleep -Seconds 3
    
    # Verify server is running
    Write-Info "Verifying server is running..."
    $ps_output = & ssh bob@pocketbot "ps aux | grep gatt_server.py | grep -v grep"
    
    if ($ps_output) {
        Write-Success "GATT server is running on Pi"
    } else {
        Write-Error "GATT server failed to start. Check logs:"
        & ssh bob@pocketbot "tail -20 /tmp/gatt_server.log"
        exit 1
    }
    
    # Show first few lines of startup
    Write-Info "GATT server startup log:"
    & ssh bob@pocketbot "head -30 /tmp/gatt_server.log 2>/dev/null | tail -15"
    
    Write-Title "DEPLOYMENT SUCCESSFUL"
    
    if (-not $SkipTest) {
        Write-Info "Now testing BLE discovery from your laptop..."
        Write-Info "This simulates what the Android S22 app will do"
        Write-Host ""
        
        # Check if ble_scan_test.py exists
        if (Test-Path "pocketbot/ble_scan_test.py") {
            Write-Info "Running BLE discovery test..."
            Write-Host ""
            
            & python pocketbot/ble_scan_test.py
            
            if ($LASTEXITCODE -eq 0) {
                Write-Title "BLE DISCOVERY TEST PASSED"
                Write-Success "Your laptop found Pocketbot!"
                Write-Success "Service UUID 0000b000 is properly advertised!"
                Write-Host ""
                Write-Info "Next step: Launch Buddy Companion on Samsung S22 and scan for Pocketbot"
            }
        } else {
            Write-Warning "Skipping test (ble_scan_test.py not found)"
            Write-Info "To test manually, run: python pocketbot/ble_scan_test.py"
        }
    }
    
    Write-Title "NEXT STEPS"
    Write-Host "1. Launch Buddy Companion app on Samsung S22" -ForegroundColor Cyan
    Write-Host "2. Press Scan" -ForegroundColor Cyan
    Write-Host "3. Wait up to 20 seconds" -ForegroundColor Cyan
    Write-Host "4. Device Pocketbot should appear in the list" -ForegroundColor Cyan
    Write-Host ""
    
} catch {
    Write-Error "Error: $_"
    exit 1
}
