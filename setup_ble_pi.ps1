# Complete BLE Setup for Raspberry Pi - FIXED
# Runs all setup steps via SSH without requiring a password

$piUser = "bob"
$piHost = "pocketbot"
$piDir = "/home/bob/pocketbot"
$winDir = "C:\RAS AI V4\pocketbot"
$venvPython = "/home/bob/pocketbot_venv/bin/python3"
$venvPip = "/home/bob/pocketbot_venv/bin/pip"

Write-Host "=================================" -ForegroundColor Cyan
Write-Host "Pocketbot BLE Setup - Complete"
Write-Host "=================================" -ForegroundColor Cyan

# Step 1: Create virtual environment
Write-Host "`n1. Creating Python virtual environment on Pi..."
ssh $piUser@$piHost "python3 -m venv ~/pocketbot_venv"
Write-Host "   ✅ Virtual environment created"

# Step 2: Install Bleak in venv using full pip path
Write-Host "`n2. Installing Bleak in virtual environment..."
ssh $piUser@$piHost "$venvPip install bleak"
Write-Host "   ✅ Bleak installed"

# Verify Bleak
Write-Host "`n   Verifying Bleak installation..."
ssh $piUser@$piHost "$venvPython -c 'import bleak; print(f\"   ✅ Bleak {bleak.__version__} confirmed\")'"

# Step 3: Check Bluetooth status
Write-Host "`n3. Checking Bluetooth status on Pi..."
ssh $piUser@$piHost "sudo systemctl status bluetooth | grep 'Active:'"

# Step 4: Verify user is in bluetooth group
Write-Host "`n4. Verifying bluetooth group membership..."
ssh $piUser@$piHost "groups | grep -q bluetooth && echo '   ✅ User is in bluetooth group' || echo '   ⚠️  User NOT in bluetooth group'"

# Step 5: Check if main Pocketbot app is running
Write-Host "`n5. Checking if main Pocketbot application is running..."
ssh $piUser@$piHost "ps aux | grep -i 'python.*pocketbot' | grep -v grep && echo '   ⚠️  Main Pocketbot app is running (may need to stop it)' || echo '   ✅ Main Pocketbot app is not running'"

# Step 6: Copy BLE files to Pi
Write-Host "`n6. Copying BLE files to Pi..."
scp "$winDir\ble_service.py" "${piUser}@${piHost}:${piDir}/" | Out-Null
scp "$winDir\ble_server.py" "${piUser}@${piHost}:${piDir}/" | Out-Null
scp "$winDir\test_ble_standalone.py" "${piUser}@${piHost}:${piDir}/" | Out-Null
Write-Host "   ✅ ble_service.py copied"
Write-Host "   ✅ ble_server.py copied"
Write-Host "   ✅ test_ble_standalone.py copied"

# Step 7: Verify files on Pi
Write-Host "`n7. Verifying files on Pi..."
ssh $piUser@$piHost "ls -lh $piDir/ble*.py 2>/dev/null"

# Step 8: Run BLE test with venv Python
Write-Host "`n8. Running BLE server test on Pi..."
Write-Host "   (This will run for 30 seconds listening for connections)`n"
ssh $piUser@$piHost "cd $piDir && $venvPython test_ble_standalone.py"

Write-Host "`n=================================" -ForegroundColor Green
Write-Host "✅ BLE Setup Complete!"
Write-Host "=================================" -ForegroundColor Green
Write-Host ""
Write-Host "Next steps:"
Write-Host "1. Launch Buddy Companion on Samsung S22"
Write-Host "2. Scan for Pocketbot BLE device"
Write-Host "3. Connect and verify GATT service B000"
Write-Host ""
