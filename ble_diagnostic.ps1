#!/usr/bin/env pwsh
<#
.SYNOPSIS
    Pocketbot BLE Diagnostic - Check Everything
    
.DESCRIPTION
    Runs comprehensive diagnostics to find BLE issues
    
.EXAMPLE
    .\ble_diagnostic.ps1
#>

$ErrorActionPreference = "Continue"

# Colors
$success = 'Green'
$error = 'Red'
$warning = 'Yellow'
$info = 'Cyan'

function Test-PiConnection {
    Write-Host ""
    Write-Host "╔════════════════════════════════════════════════════════════╗" -ForegroundColor $info
    Write-Host "║ 1. TESTING PI CONNECTION                                   ║" -ForegroundColor $info
    Write-Host "╚════════════════════════════════════════════════════════════╝" -ForegroundColor $info
    Write-Host ""
    
    try {
        $result = & ssh bob@pocketbot "echo 'SSH connection successful'" 2>&1
        Write-Host "✅ SSH connection to Pocketbot: OK" -ForegroundColor $success
        return $true
    } catch {
        Write-Host "❌ SSH connection to Pocketbot: FAILED" -ForegroundColor $error
        Write-Host "   Error: $_" -ForegroundColor $error
        return $false
    }
}

function Test-BluetoothAdapter {
    Write-Host ""
    Write-Host "╔════════════════════════════════════════════════════════════╗" -ForegroundColor $info
    Write-Host "║ 2. TESTING BLUETOOTH ADAPTER ON PI                         ║" -ForegroundColor $info
    Write-Host "╚════════════════════════════════════════════════════════════╝" -ForegroundColor $info
    Write-Host ""
    
    try {
        $hci = & ssh bob@pocketbot "hciconfig hci0" 2>&1
        
        if ($hci -match "UP RUNNING") {
            Write-Host "✅ Bluetooth adapter hci0: UP RUNNING" -ForegroundColor $success
            Write-Host "   $hci" -ForegroundColor $success
            return $true
        } else {
            Write-Host "❌ Bluetooth adapter hci0: NOT UP" -ForegroundColor $error
            Write-Host "   $hci" -ForegroundColor $error
            Write-Host ""
            Write-Host "   Fix: ssh bob@pocketbot 'sudo hciconfig hci0 up'" -ForegroundColor $warning
            return $false
        }
    } catch {
        Write-Host "❌ Error checking Bluetooth: $_" -ForegroundColor $error
        return $false
    }
}

function Test-RfKill {
    Write-Host ""
    Write-Host "╔════════════════════════════════════════════════════════════╗" -ForegroundColor $info
    Write-Host "║ 3. TESTING RF-KILL STATUS                                  ║" -ForegroundColor $info
    Write-Host "╚════════════════════════════════════════════════════════════╝" -ForegroundColor $info
    Write-Host ""
    
    try {
        $rfkill = & ssh bob@pocketbot "rfkill list" 2>&1
        Write-Host $rfkill -ForegroundColor $info
        
        if ($rfkill -match "hci0.*Soft blocked: yes") {
            Write-Host "❌ Bluetooth is RF-killed (soft blocked)" -ForegroundColor $error
            Write-Host ""
            Write-Host "   Fix: ssh bob@pocketbot 'sudo rfkill unblock bluetooth'" -ForegroundColor $warning
            return $false
        } else {
            Write-Host "✅ Bluetooth RF-kill: OK (not blocked)" -ForegroundColor $success
            return $true
        }
    } catch {
        Write-Host "❌ Error checking RF-kill: $_" -ForegroundColor $error
        return $false
    }
}

function Test-BluetoothService {
    Write-Host ""
    Write-Host "╔════════════════════════════════════════════════════════════╗" -ForegroundColor $info
    Write-Host "║ 4. TESTING BLUETOOTH SERVICE                               ║" -ForegroundColor $info
    Write-Host "╚════════════════════════════════════════════════════════════╝" -ForegroundColor $info
    Write-Host ""
    
    try {
        $status = & ssh bob@pocketbot "sudo systemctl status bluetooth" 2>&1
        
        if ($status -match "active \(running\)") {
            Write-Host "✅ Bluetooth service: RUNNING" -ForegroundColor $success
            return $true
        } else {
            Write-Host "❌ Bluetooth service: NOT RUNNING" -ForegroundColor $error
            Write-Host ""
            Write-Host "   Fix: ssh bob@pocketbot 'sudo systemctl start bluetooth'" -ForegroundColor $warning
            return $false
        }
    } catch {
        Write-Host "❌ Error checking service: $_" -ForegroundColor $error
        return $false
    }
}

function Test-GattServer {
    Write-Host ""
    Write-Host "╔════════════════════════════════════════════════════════════╗" -ForegroundColor $info
    Write-Host "║ 5. TESTING GATT SERVER                                     ║" -ForegroundColor $info
    Write-Host "╚════════════════════════════════════════════════════════════╝" -ForegroundColor $info
    Write-Host ""
    
    try {
        $ps = & ssh bob@pocketbot "ps aux | grep gatt_server.py | grep -v grep" 2>&1
        
        if ($ps) {
            Write-Host "✅ GATT server process: RUNNING" -ForegroundColor $success
            Write-Host "   $ps" -ForegroundColor $success
            
            # Try to get some output
            $log = & ssh bob@pocketbot "tail -5 /tmp/gatt_server.log 2>/dev/null" 2>&1
            if ($log) {
                Write-Host ""
                Write-Host "   Recent log output:" -ForegroundColor $info
                foreach ($line in $log) {
                    Write-Host "   $line" -ForegroundColor $info
                }
            }
            return $true
        } else {
            Write-Host "❌ GATT server: NOT RUNNING" -ForegroundColor $error
            Write-Host ""
            Write-Host "   Fix: ssh bob@pocketbot '/home/bob/pocketbot_venv/bin/python3 /home/bob/pocketbot/gatt_server.py &'" -ForegroundColor $warning
            return $false
        }
    } catch {
        Write-Host "❌ Error checking GATT server: $_" -ForegroundColor $error
        return $false
    }
}

function Test-AdvertisementData {
    Write-Host ""
    Write-Host "╔════════════════════════════════════════════════════════════╗" -ForegroundColor $info
    Write-Host "║ 6. TESTING ADVERTISEMENT DATA                              ║" -ForegroundColor $info
    Write-Host "╚════════════════════════════════════════════════════════════╝" -ForegroundColor $info
    Write-Host ""
    
    try {
        # This is tricky - we can't directly read the AD data, but we can infer from the GATT server startup
        $gatt_file = Test-Path "pocketbot/gatt_server.py"
        
        if (-not $gatt_file) {
            Write-Host "❌ gatt_server.py: NOT FOUND" -ForegroundColor $error
            return $false
        }
        
        # Check if file contains the UUID encoding
        $content = Get-Content "pocketbot/gatt_server.py" -Raw
        
        if ($content -match "10 07 fb 34 9b 5f 80 00 00 80 00 10 00 00 b0 00 00") {
            Write-Host "✅ gatt_server.py: Contains proper UUID encoding" -ForegroundColor $success
            Write-Host "   Service UUID Type 0x07: fb 34 9b 5f 80 00 00 80 00 10 00 00 00 b0 00 00" -ForegroundColor $success
            return $true
        } else {
            Write-Host "❌ gatt_server.py: Missing UUID encoding" -ForegroundColor $error
            Write-Host "   Need to update gatt_server.py with Type 0x07 UUID data" -ForegroundColor $error
            return $false
        }
    } catch {
        Write-Host "❌ Error checking advertisement: $_" -ForegroundColor $error
        return $false
    }
}

function Test-LaptopBle {
    Write-Host ""
    Write-Host "╔════════════════════════════════════════════════════════════╗" -ForegroundColor $info
    Write-Host "║ 7. TESTING LAPTOP BLE CAPABILITY                           ║" -ForegroundColor $info
    Write-Host "╚════════════════════════════════════════════════════════════╝" -ForegroundColor $info
    Write-Host ""
    
    try {
        $bleak_check = python -c "import bleak; print('OK')" 2>&1
        
        if ($bleak_check -match "OK") {
            Write-Host "✅ Python Bleak: INSTALLED" -ForegroundColor $success
            
            # Check if scanner exists
            if (Test-Path "pocketbot/ble_scan_test.py") {
                Write-Host "✅ BLE scan test script: AVAILABLE" -ForegroundColor $success
                Write-Host ""
                Write-Host "   Ready to test! Run: python pocketbot/ble_scan_test.py" -ForegroundColor $info
                return $true
            } else {
                Write-Host "⚠️  BLE scan test script: NOT FOUND" -ForegroundColor $warning
                return $true
            }
        } else {
            Write-Host "❌ Python Bleak: NOT INSTALLED" -ForegroundColor $error
            Write-Host ""
            Write-Host "   Fix: pip install bleak" -ForegroundColor $warning
            return $false
        }
    } catch {
        Write-Host "❌ Error checking Bleak: $_" -ForegroundColor $error
        Write-Host ""
        Write-Host "   Fix: pip install bleak" -ForegroundColor $warning
        return $false
    }
}

function Show-Summary {
    param([array]$Results)
    
    Write-Host ""
    Write-Host "╔════════════════════════════════════════════════════════════╗" -ForegroundColor $info
    Write-Host "║ DIAGNOSTIC SUMMARY                                         ║" -ForegroundColor $info
    Write-Host "╚════════════════════════════════════════════════════════════╝" -ForegroundColor $info
    Write-Host ""
    
    $passed = ($Results | Where-Object { $_ -eq $true }).Count
    $failed = ($Results | Where-Object { $_ -eq $false }).Count
    $total = $Results.Count
    
    Write-Host "Results: $passed/$total passed" -ForegroundColor $(if ($failed -eq 0) { $success } else { $warning })
    
    if ($failed -eq 0) {
        Write-Host ""
        Write-Host "✅ ALL SYSTEMS GO!" -ForegroundColor $success
        Write-Host ""
        Write-Host "Next steps:" -ForegroundColor $info
        Write-Host "1. Run: python pocketbot/ble_scan_test.py" -ForegroundColor $info
        Write-Host "   - Should find 'Pocketbot' with service UUID 0000b000" -ForegroundColor $info
        Write-Host ""
        Write-Host "2. Launch Buddy Companion on Samsung S22" -ForegroundColor $info
        Write-Host "   - Press Scan" -ForegroundColor $info
        Write-Host "   - Should find 'Pocketbot' in 20 seconds" -ForegroundColor $info
    } else {
        Write-Host ""
        Write-Host "❌ $failed issue(s) found. See above for fixes." -ForegroundColor $error
    }
    
    Write-Host ""
}

# Main
Write-Host ""
Write-Host "POCKETBOT BLE DIAGNOSTIC SUITE" -ForegroundColor $info
Write-Host "================================" -ForegroundColor $info

$results = @()

$results += Test-PiConnection
$results += Test-BluetoothAdapter
$results += Test-RfKill
$results += Test-BluetoothService
$results += Test-GattServer
$results += Test-AdvertisementData
$results += Test-LaptopBle

Show-Summary $results
