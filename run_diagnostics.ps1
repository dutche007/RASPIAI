# STAGE 4 DIAGNOSTICS - Run all checks at once
# Usage: .\run_diagnostics.ps1

Write-Host "`n╔════════════════════════════════════════════════════════════╗" -ForegroundColor Cyan
Write-Host "║          STAGE 4 BLE DISCOVERY DIAGNOSTICS              ║" -ForegroundColor Cyan
Write-Host "╚════════════════════════════════════════════════════════════╝`n" -ForegroundColor Cyan

# Configuration
$PI_HOST = "bob@10.235.252.153"
$DEVICE_NAME = "R5CW12Y3PSE"

Write-Host "📋 DIAGNOSTIC CHECKLIST`n" -ForegroundColor Yellow

# ========== CHECK 1: Server Running ==========
Write-Host "1️⃣  Checking if Pocketbot server is running..." -ForegroundColor Blue
$serverCheck = ssh $PI_HOST "ps aux | grep gatt_server_simple | grep -v grep"
if ($serverCheck) {
    Write-Host "   ✅ Server is RUNNING" -ForegroundColor Green
    Write-Host "   Process: $($serverCheck | Select-Object -First 1)" -ForegroundColor Gray
} else {
    Write-Host "   ❌ Server is NOT RUNNING" -ForegroundColor Red
    Write-Host "   Action: Run '/home/bob/start_ble_server.sh' on Pi" -ForegroundColor Yellow
}

# ========== CHECK 2: Bluetooth Adapter ==========
Write-Host "`n2️⃣  Checking Bluetooth adapter status..." -ForegroundColor Blue
$adapterStatus = ssh $PI_HOST "hciconfig hci0"
if ($adapterStatus -match "UP RUNNING") {
    Write-Host "   ✅ Adapter is UP and RUNNING" -ForegroundColor Green
} else {
    Write-Host "   ❌ Adapter is DOWN" -ForegroundColor Red
    Write-Host "   Action: Run 'sudo hciconfig hci0 up' on Pi" -ForegroundColor Yellow
}

# ========== CHECK 3: Discoverable Mode ==========
Write-Host "`n3️⃣  Checking if device is discoverable..." -ForegroundColor Blue
$discoverableStatus = ssh $PI_HOST "bluetoothctl show | grep Discoverable"
if ($discoverableStatus -match "yes") {
    Write-Host "   ✅ Device IS DISCOVERABLE" -ForegroundColor Green
} else {
    Write-Host "   ❌ Device is NOT discoverable" -ForegroundColor Red
    Write-Host "   Action: Run 'bluetoothctl discoverable on' on Pi" -ForegroundColor Yellow
}

# ========== CHECK 4: Device Name ==========
Write-Host "`n4️⃣  Checking device name..." -ForegroundColor Blue
$deviceName = ssh $PI_HOST "bluetoothctl show | grep Name"
Write-Host "   $deviceName" -ForegroundColor Gray

# ========== CHECK 5: ADB Device ==========
Write-Host "`n5️⃣  Checking if S22 is connected via ADB..." -ForegroundColor Blue
$adbDevices = adb devices | Select-String $DEVICE_NAME
if ($adbDevices) {
    Write-Host "   ✅ Samsung S22 is CONNECTED" -ForegroundColor Green
    Write-Host "   Device: $adbDevices" -ForegroundColor Gray
} else {
    Write-Host "   ❌ Samsung S22 NOT CONNECTED" -ForegroundColor Red
    Write-Host "   Action: Connect phone via USB" -ForegroundColor Yellow
}

# ========== CHECK 6: App Installed ==========
Write-Host "`n6️⃣  Checking if Buddy Companion is installed..." -ForegroundColor Blue
$appCheck = adb shell pm list packages | Select-String "pocketbot.companion"
if ($appCheck) {
    Write-Host "   ✅ Buddy Companion IS INSTALLED" -ForegroundColor Green
} else {
    Write-Host "   ❌ Buddy Companion NOT INSTALLED" -ForegroundColor Red
    Write-Host "   Action: Run 'adb install buddy-companion/app/build/outputs/apk/debug/app-debug.apk'" -ForegroundColor Yellow
}

# ========== CHECK 7: Clear and Reset App ==========
Write-Host "`n7️⃣  Preparing app for fresh scan..." -ForegroundColor Blue
Write-Host "   • Clearing app cache and data..." -ForegroundColor Gray
adb shell pm clear com.pocketbot.companion 2>&1 | Out-Null
Write-Host "   • Force stopping app..." -ForegroundColor Gray
adb shell am force-stop com.pocketbot.companion 2>&1 | Out-Null
Write-Host "   ✅ App cleared and ready" -ForegroundColor Green

# ========== CHECK 8: Clear Logcat ==========
Write-Host "`n8️⃣  Clearing Android logs..." -ForegroundColor Blue
adb logcat -c
Write-Host "   ✅ Logs cleared" -ForegroundColor Green

Write-Host "`n╔════════════════════════════════════════════════════════════╗" -ForegroundColor Cyan
Write-Host "║            NEXT STEPS - PERFORM THESE ACTIONS            ║" -ForegroundColor Cyan
Write-Host "╚════════════════════════════════════════════════════════════╝`n" -ForegroundColor Cyan

Write-Host "1. Open ANOTHER PowerShell terminal and run:" -ForegroundColor Yellow
Write-Host "   adb logcat -s 'BleManager' 'MainActivity' -v brief" -ForegroundColor Gray
Write-Host "   (Keep this running in the background)" -ForegroundColor Gray

Write-Host "`n2. On Samsung S22:" -ForegroundColor Yellow
Write-Host "   • Open Buddy Companion app" -ForegroundColor Gray
Write-Host "   • Wait 60 seconds for auto-scan" -ForegroundColor Gray
Write-Host "   • Check 'Diagnostic Log' at bottom" -ForegroundColor Gray
Write-Host "   • Should show 'Scanning for Pocketbot...' and results" -ForegroundColor Gray

Write-Host "`n3. Take a screenshot of:" -ForegroundColor Yellow
Write-Host "   • App screen (Diagnostic Log section)" -ForegroundColor Gray
Write-Host "   • The PowerShell logcat output" -ForegroundColor Gray

Write-Host "`n4. Report back:" -ForegroundColor Yellow
Write-Host "   • Did it find Pocketbot? YES / NO" -ForegroundColor Gray
Write-Host "   • Any error messages? Copy them" -ForegroundColor Gray
Write-Host "   • Server status from above? Copy it" -ForegroundColor Gray

Write-Host "`n━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━" -ForegroundColor Cyan
Write-Host "📊 SUMMARY" -ForegroundColor Cyan
Write-Host "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━`n" -ForegroundColor Cyan

$allGood = $serverCheck -and ($adapterStatus -match "UP RUNNING") -and ($discoverableStatus -match "yes") -and $adbDevices -and $appCheck

if ($allGood) {
    Write-Host "✅ ALL SYSTEMS GO! Ready for BLE discovery test" -ForegroundColor Green
} else {
    Write-Host "⚠️  ISSUES FOUND - See above for fixes" -ForegroundColor Yellow
}

Write-Host ""
