# EXECUTE THIS NOW: Verify BLE Advertisement in Real-Time

**Purpose**: Determine if Pi is advertising and what it contains  
**Time**: 10 minutes  
**Result**: Clear answer to: Is the BLE advertisement real or is the app the problem?

---

## TERMINAL 1: Start Packet Capture (Keep Running)

```bash
ssh bob@10.235.252.153

# Check if server is running first
ps aux | grep gatt_server_simple | grep -v grep

# If not running, start it now:
# /home/bob/start_ble_server.sh

# Start capturing BLE packets
sudo hcidump -i hci0 -R

# You should see output like:
# > 04 3E 2B 02 01 00 01 3E BD 04 EB 27 B8 1F 02 01 06 1B FF 4C 00...
# (continuous stream)
```

**What to look for**:
- Output appears continuously (every 1-2 seconds)
- Format starts with `> 04 3E`
- If nothing appears → Server not advertising

**Keep this terminal open!**

---

## TERMINAL 2: Check What's Being Advertised

```bash
ssh bob@10.235.252.153

# Simple scan to see device name
bluetoothctl
  scan on
  # Wait 5 seconds
  # You should see:
  # [NEW] Device B8:27:EB:04:BD:3E Pocketbot
  #
  # Pocketbot (without name = problem)
  # or unknown (without name = problem)
  scan off
  exit
```

**Expected Output**:
```
[NEW] Device B8:27:EB:04:BD:3E Pocketbot
```

**If You See**:
- `[NEW] Device B8:27:EB:04:BD:3E (unknown)` → Name NOT in advertisement
- `[NEW] Device B8:27:EB:04:BD:3E Pocketbot` → Name IS in advertisement ✅

---

## TERMINAL 3: Check Service UUID in Advertisement

```bash
ssh bob@10.235.252.153

# Full advertisement details
bluetoothctl
  info B8:27:EB:04:BD:3E
  exit
```

**Expected Output**:
```
Device B8:27:EB:04:BD:3E (public)
        Name: Pocketbot
        Alias: Pocketbot
        Class: 0x000000
        Icon: input-device
        Paired: no
        Trusted: no
        Blocked: no
        Connected: no
        LegacyPairing: no
        UUID: Vendor specific           (0000b000-0000-1000-8000-00805f9b34fb)
        RSSI: -65
        TxPower: 0
        Flags: 0x06
```

**Key Things**:
- `Name: Pocketbot` ✅ or ❌
- `UUID: Vendor specific (0000b000-0000-1000-8000-00805f9b34fb)` ✅ or ❌
- `RSSI: -65` (reasonable signal strength)

---

## TERMINAL 4: Test with Independent BLE Scanner

**On Samsung S22**:

Install **nRF Connect** app:
1. Play Store > Search "nRF Connect"
2. Install (by Nordic Semiconductor)
3. Open app
4. Tap "Scan" button
5. Wait 15 seconds
6. Look for "Pocketbot" in list

**You should see**:
```
Pocketbot
├─ MAC: B8:27:EB:04:BD:3E
├─ RSSI: -65 dBm
├─ Flags: 0x06
├─ TX Power: 0
├─ Local Name: "Pocketbot"
└─ Service UUIDs: 0000b000-0000-1000-8000-00805f9b34fb
```

**If Pocketbot doesn't appear**:
- Restart S22 Bluetooth (toggle off/on)
- Try scan again
- If still nothing, server is not advertising

---

## TERMINAL 5: Verify Buddy Companion Scan Filter

```bash
# Check the exact scan filter in code
cat > /tmp/check_uuid.sh << 'EOF'
#!/bin/bash

echo "=== Checking BleManager.kt Scan Filter ==="
echo ""

grep -A 5 "setServiceUuid" "C:\RAS AI V4\buddy-companion\app\src\main\java\com\pocketbot\companion\ble\BleManager.kt"

echo ""
echo "Expected:"
echo "  .setServiceUuid(ParcelUuid(POCKETBOT_SERVICE_UUID))"
echo "  where POCKETBOT_SERVICE_UUID = 0000B000-0000-1000-8000-00805F9B34FB"
EOF

bash /tmp/check_uuid.sh
```

**On Windows**:
```powershell
# View the scan filter
code "C:\RAS AI V4\buddy-companion\app\src\main\java\com\pocketbot\companion\ble\BleManager.kt"

# Search for: setServiceUuid

# Should show:
# val scanFilter = ScanFilter.Builder()
#     .setServiceUuid(ParcelUuid(POCKETBOT_SERVICE_UUID))
#     .build()

# Where POCKETBOT_SERVICE_UUID = UUID.fromString("0000B000-0000-1000-8000-00805F9B34FB")
```

---

## DIAGNOSTIC CHECKLIST

After running all terminals, fill this in:

### On Pi (hcidump):
- [ ] hcidump showing packets? YES / NO
- [ ] Packet format: `> 04 3E` ? YES / NO
- [ ] Continuous output (every 1-2 sec)? YES / NO

### On Pi (bluetoothctl scan):
- [ ] Device appears? YES / NO
- [ ] Shows name "Pocketbot"? YES / NO
- [ ] Shows as "(unknown)"? YES / NO

### On Pi (info command):
- [ ] Name: Pocketbot? YES / NO
- [ ] UUID: 0000b000...? YES / NO
- [ ] RSSI: -50 to -75? YES / NO

### On S22 (nRF Connect):
- [ ] Pocketbot appears? YES / NO
- [ ] Shows MAC: B8:27:EB:04:BD:3E? YES / NO
- [ ] Shows Service UUID? YES / NO
- [ ] Can you tap to view full data? YES / NO

### In Code (BleManager.kt):
- [ ] UUID is 0000B000-0000-1000-8000-00805F9B34FB? YES / NO
- [ ] Scan filter has setServiceUuid()? YES / NO
- [ ] Matches advertisement UUID (case-insensitive)? YES / NO

---

## INTERPRETATION

### BEST CASE: ALL YES ✅✅✅

```
✅ hcidump: Packets flowing
✅ bluetoothctl: Shows "Pocketbot" with UUID
✅ nRF Connect: Finds Pocketbot with UUID
✅ Code: Scan filter matches UUID
```

**Diagnosis**: Advertisement is PERFECT  
**Problem**: Not in Buddy Companion discovery logic  
**Next**: Debug why `onScanResult()` callback isn't finding it

---

### BAD CASE 1: Packets but No Name ❌

```
✅ hcidump: Packets flowing
❌ bluetoothctl: Shows "(unknown)"
❌ nRF Connect: Shows device but no name
❌ Code: UUID filter won't match (needs service UUID)
```

**Diagnosis**: Device name NOT in advertisement  
**Root Cause**: gatt_server_simple.py not adding name to AD data  
**Fix**:
```bash
ssh bob@10.235.252.153

# Check if name is set
hciconfig hci0 name

# Should show: hci0:   Name: 'Pocketbot'
# If not:
sudo hciconfig hci0 name Pocketbot

# Restart server
/home/bob/start_ble_server.sh
```

---

### BAD CASE 2: Name but No Service UUID ❌❌

```
✅ hcidump: Packets flowing
✅ bluetoothctl: Shows "Pocketbot"
✅ nRF Connect: Finds "Pocketbot"
❌ But no service UUID visible
❌ Scan filter requires UUID (won't match)
```

**Diagnosis**: Device name in AD data, but service UUID NOT in AD data  
**Root Cause**: gatt_server_simple.py not adding UUID to advertisement  
**Fix**:
Check [gatt_server_simple.py](C:/RAS%20AI%20V4/pocketbot/gatt_server_simple.py) line ~150:
```python
# Should have:
# AD_DATA with service UUID (0000b000 in reverse byte order)
# 10 07 fb 34 9b 5f 80 00 00 80 00 10 00 00 b0 00 00
```

If missing, need to add UUID to advertisement command.

---

### BAD CASE 3: No Packets at All ❌❌❌

```
❌ hcidump: NO packets
❌ bluetoothctl: No device
❌ nRF Connect: Empty
❌ Nothing works
```

**Diagnosis**: Server not advertising  
**Root Cause**: Server process crashed or not started  
**Fix**:
```bash
ssh bob@10.235.252.153

# Check if running
ps aux | grep gatt_server_simple

# If not:
/home/bob/start_ble_server.sh

# Check status
hciconfig hci0
# Should show: UP RUNNING PSCAN ISCAN

# If not UP:
sudo hciconfig hci0 up
```

---

### BAD CASE 4: Everything Visible, Buddy Companion Still Doesn't Find ❌

```
✅ All independent scanners: Find Pocketbot with UUID
✅ hcidump: Normal
✅ nRF Connect: Perfect
❌ Buddy Companion: "No devices found"
```

**Diagnosis**: Not an advertisement issue, app logic problem  
**Root Cause**: Buddy Companion's onScanResult() not being called OR name check failing  
**Check**:
```kotlin
// In BleManager.kt onScanResult()

// This checks if NAME contains "Pocketbot"
if (name.contains(POCKETBOT_NAME, ignoreCase = true)) {
    connectToDevice(bleDevice)
}

// If the device name from advertisement is different, it won't match
// E.g., if Pi sends "pocketbot" but code expects "Pocketbot"
```

**Fix**: Check if name matches exactly (case-insensitive should work though)

---

## QUICK DECISION TREE

```
Run all diagnostics above
  ↓
"Pocketbot" in hcidump AND bluetoothctl AND nRF Connect?
  ├─ YES → Go to "BEST CASE: ALL YES"
  │        (Problem is in app callback, not advertisement)
  │
  └─ NO → Check which are missing:
     ├─ No name? → Fix: hciconfig hci0 name Pocketbot
     ├─ No UUID? → Fix: Add UUID to gatt_server_simple.py AD data
     ├─ No packets at all? → Fix: Start server
     └─ Unknown? → Debug: Why is name not in advertisement?
```

---

## SUMMARY

This diagnostic will tell you:
1. ✅ Is Pi advertising? (hcidump)
2. ✅ Does it have a name? (bluetoothctl)
3. ✅ Does it have service UUID? (info command)
4. ✅ Can independent scanner find it? (nRF Connect)
5. ✅ Does app scan filter match? (code review)

Result: **Clear identification of whether problem is server or app**

---

**Expected time to complete**: 10 minutes  
**Expected clarity level**: 100% - You'll know exactly what's wrong
