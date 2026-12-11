# STAGE 4 DEBUG GUIDE: Troubleshooting No Discovery

**Issue**: Pocketbot not discovered by Buddy Companion app on Samsung S22  
**Date**: 2026-12-11  
**Status**: Investigating

---

## 🔍 Debugging Strategy

We'll monitor **both sides** simultaneously:
1. **Server-side**: Pocketbot BLE GATT server logs
2. **Client-side**: Buddy Companion app logs via ADB

---

## PART 1: CHECK SERVER LOGS (Pocketbot Pi)

### View Real-Time Server Logs

```bash
# SSH into Pi
ssh bob@10.235.252.153

# Watch server logs in real-time
tail -f /tmp/ble_server.log

# In another terminal, check Bluetooth status
bluetoothctl show | grep -E "(Name|Discoverable|Pairable|Powered)"

# Check if adapter sees scan requests
hciconfig hci0
```

### Key Log Indicators to Look For

**✅ Good Signs:**
```
Step 2: Powering on Bluetooth...     ← Bluetooth enabled
Step 4: Enabling discoverable mode...  ← Discoverable mode active
Device Name: Pocketbot                ← Device name set correctly
Service UUID: 0000b000...             ← UUID configured
Discoverable: yes                     ← Should stay YES
```

**❌ Bad Signs:**
```
Discoverable was disabled, re-enabling...  ← Keeps disabling!
Step 1: Verifying Bluetooth adapter... ERROR  ← Adapter not UP
Powered: no                                   ← Bluetooth turned off
```

### Sample Server Log Output

```
2026-12-11 21:11:43,540 - INFO - OK: Bluetooth adapter hci0 is UP
2026-12-11 21:11:44,622 - INFO - Step 2: Powering on Bluetooth...
2026-12-11 21:11:44,661 - INFO - Step 3: Setting device name...
2026-12-11 21:11:44,706 - INFO - Step 4: Enabling discoverable mode...
2026-12-11 21:11:44,747 - INFO - Step 5: Enabling pairable mode...
2026-12-11 21:11:44,770 - INFO -   Device: B8:27:EB:04:BD:3E
2026-12-11 21:11:44,771 - INFO - ✅ BLE GATT Server is Running!
```

---

## PART 2: CHECK ANDROID APP LOGS (Samsung S22)

### Prerequisites

You need **ADB** (Android Debug Bridge) installed and phone connected.

**Check Connection:**
```bash
adb devices
# Output should show your device:
# R5CW12Y3PSE    device
```

### Real-Time Log Capture

**Method 1: Filter for BLE logs only**

```bash
# Clear previous logs
adb logcat -c

# Capture BLE-related logs only
adb logcat -s "BleManager" "MainActivity" -v brief

# In Buddy Companion:
# 1. Open app
# 2. Watch logs appear
# 3. Look for "Scanning for Pocketbot..."
# 4. After 30 seconds, check for "Found:" or error messages
```

**Method 2: Capture to file**

```bash
# Start capture to file
adb logcat -s "BleManager" -v time > ble_debug.log &

# Open Buddy Companion on S22, wait 30 seconds, close app

# Stop capture (Ctrl+C or kill the PID)

# View results
cat ble_debug.log
```

**Method 3: Android Studio Logcat**

If you have Android Studio open:
1. Click **Logcat** tab (bottom of IDE)
2. Filter by tag: "BleManager"
3. Set log level to Verbose
4. Open app on S22
5. Watch logs in real-time

### Expected Log Output (If Working)

```
I/BleManager: 🔍 Scanning for Pocketbot...
D/BluetoothLeScanner: Scan started
I/BleManager: ✅ Found: Pocketbot (B8:27:EB:04:BD:3E) RSSI: -65 dBm
I/BleManager: 🔗 Connecting to Pocketbot...
D/BluetoothGatt: onConnectionStateChange() status: 0
I/BleManager: ✅ Connected to Pocketbot
```

### Expected Log Output (If NOT Working)

```
I/BleManager: 🔍 Scanning for Pocketbot...
D/BluetoothLeScanner: Scan started
(30 seconds pass with no "Found:" message)
I/BleManager: ❌ Scan timeout - no devices found
```

---

## PART 3: CHECK APP DIAGNOSTIC OUTPUT

The Buddy Companion app displays diagnostic logs in its UI!

**To View in App:**
1. Open Buddy Companion
2. Scroll to bottom
3. See "Diagnostic Log" section
4. It shows all BLE operations

**What to Look For:**
```
✅ BleManager initialized
✅ Scanning for Pocketbot...
✅ Found: Pocketbot (B8:27:EB:04:BD:3E) RSSI: -65 dBm

❌ Bluetooth not available or disabled
❌ Missing Bluetooth permissions
❌ Scan failed with error code: 2
```

---

## TROUBLESHOOTING CHECKLIST

### 1️⃣ SERVER SIDE - Is Pocketbot advertising?

```bash
# Check if server is running
ps aux | grep gatt_server_simple

# Expected: One line with "gatt_server_simple.py"
# If NOTHING: Server crashed, restart it!
```

**If not running:**
```bash
# Restart the server
/home/bob/start_ble_server.sh

# Wait 2 seconds and check status
sleep 2
ps aux | grep gatt_server_simple
```

### 2️⃣ BLUETOOTH ADAPTER - Is it in correct mode?

```bash
# Check discoverable status
bluetoothctl show | grep Discoverable

# Expected: Discoverable: yes

# If "no", re-enable it
bluetoothctl discoverable on

# Wait 2 seconds and check
sleep 2
bluetoothctl show | grep Discoverable
```

### 3️⃣ DEVICE NAME - Is it set to "Pocketbot"?

```bash
# Check device name
bluetoothctl show | grep Name

# Expected: Name: pocketbot

# If wrong, set it
bluetoothctl system-alias Pocketbot
```

### 4️⃣ BLUETOOTH POWER - Is it ON?

```bash
# Check power state
bluetoothctl show | grep Powered

# Expected: Powered: yes

# If no, power it on
bluetoothctl power on
```

### 5️⃣ ADAPTER UP - Is hci0 running?

```bash
# Check adapter status
hciconfig hci0

# Expected to see: UP RUNNING

# If DOWN, bring it up
sudo hciconfig hci0 up
```

### 6️⃣ APP PERMISSIONS - Does app have Bluetooth access?

**On S22, check:**
1. Settings > Apps > Buddy Companion
2. Permissions
3. Look for:
   - ✅ Bluetooth
   - ✅ Nearby Devices
   - ✅ Location (required for scanning)

**If missing:**
1. Settings > Apps > Buddy Companion > Permissions
2. Grant all permissions
3. Restart app

### 7️⃣ SCAN FILTER - Is UUID filter correct?

The app scans for UUID: `0000B000-0000-1000-8000-00805F9B34FB`

**Check in BleManager.kt:**
```kotlin
val POCKETBOT_SERVICE_UUID = UUID.fromString("0000B000-0000-1000-8000-00805F9B34FB")

val scanFilter = ScanFilter.Builder()
    .setServiceUuid(ParcelUuid(POCKETBOT_SERVICE_UUID))
    .build()
```

This UUID **MUST** match what Pocketbot advertises.

---

## STEP-BY-STEP DEBUG SESSION

### On Raspberry Pi

```bash
# Terminal 1: Watch server logs
ssh bob@10.235.252.153
tail -f /tmp/ble_server.log

# Terminal 2: Monitor Bluetooth
ssh bob@10.235.252.153
watch -n 1 "bluetoothctl show | grep -E '(Discoverable|Powered|Name)'"

# Terminal 3: Check adapter
ssh bob@10.235.252.153
watch -n 1 "hciconfig hci0 | head -5"
```

### On Windows (ADB)

```bash
# Terminal: Watch app logs
adb logcat -s "BleManager" "MainActivity" -v brief

# Or capture to file for analysis
adb logcat -s "BleManager" -v time > ble_debug.log
```

### On Samsung S22

1. Clear Buddy Companion data:
   - Settings > Apps > Buddy Companion > Storage > Clear Cache & Data
2. Force stop:
   - Settings > Apps > Buddy Companion > Force Stop
3. Open Buddy Companion
4. Watch logs on both Pi and Windows terminal
5. Wait 30-60 seconds
6. Check "Diagnostic Log" section in app

---

## COMMON ISSUES & SOLUTIONS

### Issue: "Discoverable was disabled, re-enabling..."

**Root Cause**: Bluetooth adapter losing state  
**Solution**:
1. Check if hciconfig shows UP
2. Restart BLE server: `/home/bob/start_ble_server.sh`
3. Manually set: `bluetoothctl discoverable on`

### Issue: "Scan failed with error code: 2"

**Root Cause**: Bluetooth not fully initialized  
**Solution**:
1. Close and restart Buddy Companion
2. Check if Bluetooth is enabled on S22
3. Restart S22 Bluetooth: Settings > Bluetooth > toggle off/on

### Issue: "Missing Bluetooth permissions"

**Root Cause**: App doesn't have required permissions  
**Solution**:
1. Settings > Apps > Buddy Companion > Permissions
2. Grant: BLUETOOTH, NEARBY_DEVICES, LOCATION
3. Restart app

### Issue: "Bluetooth not available or disabled"

**Root Cause**: Bluetooth is off on S22  
**Solution**:
1. Settings > Bluetooth > toggle ON
2. Wait 5 seconds
3. Restart Buddy Companion

### Issue: Pocketbot appears then immediately disconnects

**Root Cause**: Connection fails during service discovery  
**Solution**:
1. Update BleManager.kt with better error logging
2. Check GATT descriptor handling
3. Verify characteristic UUIDs match Phase 1 implementation

---

## ENHANCED LOGGING - BUILD DEBUG VERSION

To get MORE detailed logs, we can rebuild the app with verbose logging:

### Add Debug Logging to BleManager

Edit `BleManager.kt` and add this to `startScanning()`:

```kotlin
@SuppressLint("MissingPermission")
fun startScanning() {
    if (isScanning) {
        addLog("⚠️ Already scanning")
        Log.d(TAG, "Already scanning")
        return
    }

    if (!hasRequiredPermissions()) {
        addLog("❌ MISSING PERMISSIONS: Check app settings!")
        Log.e(TAG, "Missing: BLUETOOTH_SCAN, BLUETOOTH_CONNECT, LOCATION")
        // List which permissions are missing
        if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.S) {
            val scan = ActivityCompat.checkSelfPermission(context, Manifest.permission.BLUETOOTH_SCAN)
            val connect = ActivityCompat.checkSelfPermission(context, Manifest.permission.BLUETOOTH_CONNECT)
            Log.e(TAG, "BLUETOOTH_SCAN: ${scan == PackageManager.PERMISSION_GRANTED}")
            Log.e(TAG, "BLUETOOTH_CONNECT: ${connect == PackageManager.PERMISSION_GRANTED}")
        }
        return
    }

    if (!isBluetoothAvailable()) {
        addLog("❌ BLUETOOTH DISABLED on device!")
        Log.e(TAG, "Bluetooth adapter: $bluetoothAdapter, Enabled: ${bluetoothAdapter?.isEnabled}")
        return
    }

    // Log scan parameters
    Log.d(TAG, "Starting scan with:")
    Log.d(TAG, "  Service UUID: $POCKETBOT_SERVICE_UUID")
    Log.d(TAG, "  Device Name: $POCKETBOT_NAME")
    Log.d(TAG, "  Scan Mode: LOW_LATENCY")
    
    isScanning = true
    _connectionState.value = BleConnectionState.SCANNING
    addLog("🔍 Scanning for Pocketbot...")
    addLog("   UUID: 0000B000-0000-1000-8000-00805F9B34FB")
    
    // ... rest of scan setup
}
```

Then rebuild:
```bash
cd C:\RAS AI V4\buddy-companion
./gradlew assembleDebug
adb install app/build/outputs/apk/debug/app-debug.apk
```

---

## NEXT STEPS

**Please Run This Debug Session:**

1. **Terminal 1 (Pi)**: `ssh bob@10.235.252.153 && tail -f /tmp/ble_server.log`
2. **Terminal 2 (ADB)**: `adb logcat -s "BleManager" "MainActivity" -v brief`
3. **On S22**: Open Buddy Companion
4. **Wait**: 30-60 seconds
5. **Report**: What do you see in:
   - Terminal 1 (server logs)?
   - Terminal 2 (app logs)?
   - App screen (diagnostic log)?

**Send back:**
- Screenshots of logs from both terminals
- Any error messages
- What state the app gets stuck in

---

## APPENDIX: QUICK COMMANDS

**Check everything at once:**
```bash
# Pi
ssh bob@10.235.252.153 "echo '=== SERVER ===' && ps aux | grep gatt_server_simple | grep -v grep && echo '=== BLUETOOTH ===' && bluetoothctl show | grep -E '(Name|Discoverable|Powered)' && echo '=== ADAPTER ===' && hciconfig hci0 | head -3"

# S22
adb devices && adb logcat -c && adb logcat -s "BleManager" -v brief &
# Then open app
```

**Restart everything:**
```bash
# Pi
ssh bob@10.235.252.153 "/home/bob/start_ble_server.sh"

# S22
adb shell am force-stop com.pocketbot.companion
adb shell am start -n com.pocketbot.companion/.MainActivity
```

---

**STATUS: AWAITING DEBUG LOGS FROM USER**
