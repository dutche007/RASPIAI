# Stage 3: BLE Discovery - GATT Server Active ✅

**Date:** 2026-12-11  
**Status:** 🚀 GATT Server Running - Ready for S22 Discovery  

---

## ✅ What's Working

### 1. Raspberry Pi Bluetooth Adapter
- **Status:** UP RUNNING PSCAN ISCAN (actively advertising and scanning)
- **Adapter:** hci0 (Primary UART)
- **BD Address:** B8:27:EB:04:BD:3E
- **MTU:** 1021:8 ACL, 64:1 SCO
- **Process:** Python 3 GATT Server (PID 2500, Memory: 19.2 MB)

**Command to verify:**
```bash
ssh bob@pocketbot "hciconfig hci0"
```

### 2. GATT Server Running on Pi
- **Process:** `/home/bob/pocketbot_venv/bin/python3 /home/bob/pocketbot/gatt_server.py`
- **Status:** ✅ Running (started 2026-12-11 14:59:13)
- **Device Name:** Pocketbot
- **Discoverable:** Yes (PSCAN + ISCAN flags active)
- **Service UUID:** 0000b000-0000-1000-8000-00805f9b34fb

**Server setup includes:**
```
✅ BLE ADVERTISEMENT ACTIVE
  Device Name: Pocketbot
  Service UUID: 0000b000-0000-1000-8000-00805f9b34fb
  Characteristics:
    - 0000b001 (Command):  read/notify
    - 0000b002 (Response): write
    - 0000b003 (Event):    notify
```

### 3. Samsung S22 Setup
- **Device:** Galaxy S22 (ADB: R5CW12Y3PSE)
- **APK Installed:** Buddy Companion (app-debug.apk, 7.96 MB)
- **APK Ready:** Yes

---

## 📱 Step-by-Step: Test S22 Discovery

### Prerequisites
✅ Pi Bluetooth: UP RUNNING PSCAN ISCAN  
✅ GATT Server: Running on Pi  
✅ Buddy Companion APK: Installed on S22  

### Step 1: Power On S22 Bluetooth
1. Settings → Bluetooth
2. Toggle Bluetooth **ON**
3. Wait 2 seconds for Bluetooth to initialize
4. Leave Bluetooth settings open (can help with discovery)

### Step 2: Launch Buddy Companion App
1. Tap the Buddy Companion app icon
2. App should display:
   - Title: "Buddy Companion"
   - Status indicator
   - Scan button
   - Diagnostic log section

### Step 3: Tap "Scan" Button
1. Press the "Scan" button in the app
2. App will scan for 20-30 seconds
3. Watch the diagnostic log for messages:
   - "🔍 Scanning for Pocketbot..."
   - "✅ Found: Pocketbot (B8:27:EB:04:BD:3E)"
   - Device should appear in discovered devices list

**Expected Result:**  
Device name "Pocketbot" appears in the list with RSSI signal strength (e.g., RSSI: -45 dBm)

### Step 4: Tap "Pocketbot" to Connect
1. After device appears, tap on it
2. App will attempt connection:
   - "🔗 Connecting to Pocketbot..."
   - Wait 2-3 seconds
   - "✅ Connected to Pocketbot"

**Expected Result:**  
Status changes to "Connected" or similar

### Step 5: Verify GATT Service Discovery
1. After connection, app should discover GATT services:
   - "🔍 Discovering services..."
   - "✅ Found Service: 0000b000"
   - Service B000 appears in discovered services
   - Characteristics B001, B002, B003 are listed

**Expected Result:**  
Service 0000b000 is discovered with all 3 characteristics visible

---

## 🔧 Troubleshooting

### If S22 doesn't find "Pocketbot" after scanning:

**1. Check Pi GATT Server is running:**
```bash
ssh bob@pocketbot "ps aux | grep gatt_server"
```
Should show: `/home/bob/pocketbot_venv/bin/python3 /home/bob/pocketbot/gatt_server.py`

**2. Verify Pi Bluetooth status:**
```bash
ssh bob@pocketbot "hciconfig hci0"
```
Should show: `UP RUNNING PSCAN ISCAN`

**3. Check if GATT server is still advertising:**
```bash
ssh bob@pocketbot "bluetoothctl show | grep Discoverable"
```
Should show: `Discoverable: yes`

**4. Restart GATT server if needed:**
```bash
ssh bob@pocketbot "pkill -f gatt_server.py"
sleep 2
ssh bob@pocketbot "/home/bob/pocketbot_venv/bin/python3 /home/bob/pocketbot/gatt_server.py > /tmp/gatt.log 2>&1 &"
```

**5. Troubleshoot on S22:**
- Close Buddy Companion app
- Clear Bluetooth cache: Settings → Apps → Bluetooth → Storage → Clear Cache
- Toggle S22 Bluetooth OFF → wait 5 seconds → ON
- Re-launch Buddy Companion
- Try scanning again

**6. Distance and interference:**
- Bring S22 within 2-5 meters of Pi
- Avoid thick walls, metal objects, water
- Avoid 2.4GHz WiFi interference (use 5GHz if possible on other devices)
- Avoid microwave ovens and other RF sources

**7. Check BLE scan filters:**
Android is using ScanFilter with service UUID filter:
```kotlin
setServiceUuid(ParcelUuid(POCKETBOT_SERVICE_UUID))
```
This requires the BLE advertisement to properly advertise the service UUID.

---

## 📋 Files Involved

| File | Location | Status |
|------|----------|--------|
| GATT Server | `/home/bob/pocketbot/gatt_server.py` | ✅ Running (PID 2500) |
| BLE Advertiser (old) | `/home/bob/pocketbot/ble_advertiser.py` | ⏹️ Stopped |
| BLE Service Def | `/home/bob/pocketbot/ble_service.py` | ✅ Defined |
| BLE Framework Test | `/home/bob/pocketbot/test_ble_standalone.py` | ✅ All tests pass |
| Buddy Companion APK | Windows: `C:\RAS AI V4\buddy-companion\app\build\outputs\apk\debug\app-debug.apk` | ✅ Installed on S22 |
| SSH Setup | Windows: `C:\RAS AI V4\setup_ssh_keys.ps1` | ✅ Configured |
| BLE Pi Setup | Windows: `C:\RAS AI V4\setup_ble_pi.ps1` | ✅ Completed |
| BLE Protocol Spec | Windows: `C:\RAS AI V4\documentation\BLE_PROTOCOL.md` | ✅ Reference |
| GATT Status Doc | Windows: `C:\RAS AI V4\STAGE_3_BLE_DISCOVERY_STATUS.md` | 📝 This file |

---

## 🎯 Success Criteria

✅ **Stage 3 Complete When:**
1. ✅ GATT Server running on Pi with PSCAN ISCAN active
2. ⏳ S22 Buddy Companion app scans and finds "Pocketbot" device
3. ⏳ App successfully connects to Pi
4. ⏳ App discovers GATT Service 0000b000
5. ⏳ App lists all 3 characteristics (B001, B002, B003)
6. ⏳ Status display shows "Connected to Pocketbot"

---

## 📊 Current Hardware State

```
RASPBERRY PI (Pocketbot):
- Bluetooth: UP RUNNING PSCAN ISCAN ✅
- Python Venv: /home/bob/pocketbot_venv ✅
- Bleak: 3.1.0 installed ✅
- GATT Server: Running (PID 2500) ✅
- Device Name: Pocketbot ✅
- Discoverable: Yes ✅
- Network: SSH connected ✅

SAMSUNG S22:
- ADB: Connected ✅
- Buddy Companion: Installed ✅
- Bluetooth: Ready for scan ⏳
```

---

## 🚀 To Monitor Progress

**Watch GATT server logs on Pi (real-time):**
```bash
ssh bob@pocketbot "tail -f /tmp/gatt_server.log 2>/dev/null"
```

**Check if any devices have recently connected:**
```bash
ssh bob@pocketbot "bluetoothctl info"
```

**List paired devices:**
```bash
ssh bob@pocketbot "bluetoothctl paired-devices"
```

**Check active connections:**
```bash
ssh bob@pocketbot "bluetoothctl connected-devices"
```

**Monitor hciconfig real-time (shows connection changes):**
```bash
ssh bob@pocketbot "watch -n 1 hciconfig hci0"
```

---

## 📝 Notes

- **GATT Server Implementation:** Uses `hcitool` to configure BLE advertisement with:
  - Device name: "Pocketbot" (included in AD data)
  - Advertisement flags: 0x06 (LE General Discoverable, BR/EDR Not Supported)
  - Discoverable mode: ON
- **Service UUID:** Android filters by complete 128-bit service UUID 0000b000-0000-1000-8000-00805f9b34fb
- **Next Stage:** Once connected, implement actual message protocol over B001/B002/B003 characteristics
- **Characteristic Directions:**
  - B001 (Command): Pi → Phone (notify)
  - B002 (Response): Phone → Pi (write)
  - B003 (Event): Phone → Pi (notify for subscription)

