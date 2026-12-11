# 🚀 IMMEDIATE ACTION: BLE DISCOVERY TEST

## CURRENT SYSTEM STATUS ✅

**Server:**
- Status: ✅ RUNNING (PID 1782)
- Bluetooth: ✅ UP RUNNING
- Discoverable: ✅ YES (timeout: 180s)
- Device: ✅ Pocketbot

**Android:**
- Device: ✅ CONNECTED (R5CW12Y3PSE)
- App: ✅ INSTALLED
- Status: ✅ CLEARED and READY

**Everything looks good!** Now let's test if discovery actually works.

---

## ⏱️ THIS WILL TAKE 5 MINUTES

### Step 1: Start Logging (Windows Terminal)

**Run this FIRST in a PowerShell terminal:**

```powershell
adb logcat -c
adb logcat -s "BleManager" "MainActivity" "BluetoothAdapter" -v brief
```

**Keep this terminal open and running.** It will show every BLE operation.

---

### Step 2: Open App on S22 (Phone)

**On Samsung S22:**

1. Unlock phone
2. Tap Buddy Companion icon
3. **Wait 30 seconds** (app auto-scans)
4. **Scroll to bottom** and look for "Diagnostic Log" section
5. Take a screenshot

**What to expect:**
- If working: You'll see "🔍 Scanning for Pocketbot..." then "✅ Found: Pocketbot"
- If broken: You'll see "❌ Scan timeout - no devices found"

---

### Step 3: Watch Logcat Output (Windows Terminal)

**While the app is scanning, watch the terminal where you ran `adb logcat`.**

**Expected to see:**
```
D/BleManager: 🔍 Scanning for Pocketbot...
I/BluetoothLeScanner: Scan started
D/BleManager: ✅ Found: Pocketbot (B8:27:EB:04:BD:3E) RSSI: -65 dBm
D/BleManager: 🔗 Connecting to Pocketbot...
```

**If you see errors:**
```
E/BleManager: ❌ Scan failed with error code: 2
E/BleManager: ❌ Bluetooth not available
E/BleManager: ❌ Missing permissions
```

---

### Step 4: Report Results

**After 60 seconds, tell me:**

1. **Did the app find Pocketbot? YES / NO**

2. **What does the app Diagnostic Log show?**
   - Screenshot or copy-paste the text

3. **What errors appeared in the logcat?**
   - Copy-paste any red lines starting with E/ or errors

4. **Did the app connect or just scan?**
   - Did it get past "Scanning..." state?

---

## 🔍 WHAT EACH RESULT MEANS

### ✅ SUCCESS: "Found: Pocketbot" appears

Great! Discovery works. Next steps:
1. Implement GATT characteristic handlers (Phase 2)
2. Add read/write handlers to BleManager
3. Test message exchange over BLE

---

### ❌ FAILURE: "Scan timeout - no devices found"

**Possible causes:**

1. **Phone Bluetooth is OFF**
   - Fix: Settings > Bluetooth > toggle ON

2. **App missing Bluetooth permissions**
   - Fix: Settings > Apps > Buddy Companion > Permissions > grant Bluetooth + Location

3. **Scan filter too strict (UUID mismatch)**
   - Pocketbot advertises UUID 0000B000...
   - App scans for UUID 0000B000...
   - If different: Need to fix BleManager.kt scan filter

4. **Bluetooth adapter on Pi lost state**
   - Fix: `ssh bob@10.235.252.153 "bluetoothctl power on && bluetoothctl discoverable on"`

5. **BLE advertisement not working**
   - Pocketbot might not actually be advertising the service UUID
   - Need to verify with `hcitool`

---

### ❌ FAILURE: "Missing Bluetooth permissions"

**On S22:**
1. Settings > Apps > Buddy Companion
2. Permissions
3. Turn ON:
   - Bluetooth
   - Nearby devices
   - Location (required for BLE scanning)
4. Close and reopen Buddy Companion

---

### ❌ FAILURE: "Scan failed with error code: 2"

**Error code 2 = Bluetooth not ready**

**Restart Bluetooth on S22:**
1. Settings > Bluetooth > toggle OFF
2. Wait 2 seconds
3. Settings > Bluetooth > toggle ON
4. Wait 5 seconds
5. Open Buddy Companion again

---

## 🛠️ TROUBLESHOOTING COMMANDS

**If discovery fails, run these in order:**

```bash
# 1. Verify server is still running
ssh bob@10.235.252.153 "ps aux | grep gatt_server_simple"

# 2. Force Bluetooth on
ssh bob@10.235.252.153 "bluetoothctl power on && bluetoothctl discoverable on"

# 3. Check adapter
ssh bob@10.235.252.153 "hciconfig hci0 up"

# 4. Restart server
ssh bob@10.235.252.153 "/home/bob/start_ble_server.sh"

# 5. Clear app data and try again
adb shell pm clear com.pocketbot.companion
adb shell am start -n com.pocketbot.companion/.MainActivity
```

---

## ⏰ TIMER

**You have 5 minutes:**
1. Start logcat (1 min)
2. Open app and wait for scan (1 min)
3. Check results (1 min)
4. Report back (2 min)

**GO!**
