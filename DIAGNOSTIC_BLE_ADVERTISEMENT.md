# DIAGNOSTIC: Verify BLE Advertisement at Radio Level

**Goal**: Establish whether Pocketbot is genuinely transmitting BLE advertisements with the correct data

**Estimated Time**: 15-20 minutes

**Success Criteria**: Can independently verify what's being broadcast

---

## PHASE 1: Capture Raw BLE Advertisements on Pi

### Step 1: Enable BLE Packet Capture

SSH into Pi and start packet capture:

```bash
ssh bob@10.235.252.153

# Stop any existing monitoring
sudo killall hcidump 2>/dev/null || true
sleep 1

# Start capturing all BLE packets
sudo hcidump -i hci0 -R

# Leave this running in a terminal
```

**Expected Output** (should see constant stream of packets):
```
> 04 3E 2B 02 01 00 01 3E BD 04 EB 27 B8 1F 02 01 06 1B FF 4C 00 02 01 00
...
> 04 3E 2B 02 01 00 01 3E BD 04 EB 27 B8 1F 02 01 06 1B FF 4C 00 02 01 00
...
```

**What This Means**:
- `04 3E` = HCI LE Meta Event
- `1F` = Data length (31 bytes)
- `02 01 06` = Flags (discoverable, BR/EDR not supported)
- Rest = Advertisement data

**If You See Nothing**:
- Server is not advertising
- Run: `ssh bob@10.235.252.153 "/home/bob/start_ble_server.sh"`
- Wait 5 seconds
- Try capture again

---

### Step 2: Parse Advertisement Data

In **another terminal** (keep hcidump running), decode the actual data:

```bash
ssh bob@10.235.252.153

# Use gatttool to get advertising info
sudo gatttool -i hci0 -D

# Or use bluetoothctl to scan
bluetoothctl
  scan on
  # Watch for Pocketbot to appear
  # Note the address and RSSI
  scan off
  exit
```

**Expected Output from gatttool**:
```
hci0:   Type: Primary  Bus: UART
        BD Address: B8:27:EB:04:BD:3E  ACL MTU: 1021:8  SCO MTU: 64:1
        UP RUNNING PSCAN ISCAN
        RX bytes:5183667 acl:2 sco:0 events:136420 errors:0
        TX bytes:50849 acl:4 sco:0 commands:351 errors:0
```

**Expected Output from bluetoothctl scan**:
```
Discovery started
[NEW] Device B8:27:EB:04:BD:3E Pocketbot
      RSSI: -65
      Flags: 0x06
      TX Power: 0x00
      Complete Local Name: Pocketbot
      Complete 128-bit Services: 0000b000-0000-1000-8000-00805f9b34fb
```

**If Pocketbot doesn't appear**:
- Server is not advertising properly
- Check: `ps aux | grep gatt_server_simple`
- Restart: `/home/bob/start_ble_server.sh`

---

## PHASE 2: Check Advertisement Content

### Step 1: Extract Device Name

```bash
ssh bob@10.235.252.153

# Use hcitool to read advertising data
sudo hcitool -i hci0 lescan

# This will show:
# B8:27:EB:04:BD:3E (unknown)  ← No name!
# or
# B8:27:EB:04:BD:3E Pocketbot  ← Name is here!
```

**What We're Looking For**:
- Device address: `B8:27:EB:04:BD:3E` (matches Pocketbot)
- Device name: `Pocketbot` (or `pocketbot`)

**If You See `(unknown)`**:
- Name is not being advertised
- Check: `sudo hciconfig hci0 name`
- Should show: `hci0:   Name: 'Pocketbot'`
- If wrong, set it: `sudo hciconfig hci0 name Pocketbot`

---

### Step 2: Check Service UUID in Advertisement

```bash
ssh bob@10.235.252.153

# Install and use a hex parser
sudo apt-get install -y net-tools

# Or manually parse from hcidump output
# Look for: 10 07 fb 34 9b 5f 80 00 00 80 00 10 00 00 b0 00 00
#
# In reverse byte order:
# 0000b000-0000-1000-8000-00805f9b34fb ← This is our service UUID

# Verify with bluetoothctl
bluetoothctl
  scan on
  # Wait 5 seconds
  # Look for Pocketbot
  # It should show:
  #   Complete 128-bit Services: 0000b000-0000-1000-8000-00805f9b34fb
```

**Expected AD Structure**:
```
Flag (02 01 06)
├─ 02      = Length
├─ 01      = Type (Flags)
└─ 06      = Value (LE General Discoverable, BR/EDR Not Supported)

Complete Local Name (09 09 "Pocketbot")
├─ 09      = Length
├─ 09      = Type (Complete Local Name)
└─ 50 6F 63 6B 65 74 62 6F 74 = "Pocketbot" in hex

128-bit Service UUID (10 07 ...)
├─ 10      = Length (16 bytes)
├─ 07      = Type (Complete List of 128-bit Service UUIDs)
└─ 0000b000-0000-1000-8000-00805f9b34fb (reversed in advertisement)
```

---

## PHASE 3: Independent BLE Scanner Test

### Step 1: Use Android Native Scanner

On Samsung S22:
```
1. Settings > Bluetooth
2. Scan for devices
3. Look for "Pocketbot" in the list
4. Note the MAC address and RSSI
5. Tap to see full advertisement data
```

**Expected to See**:
```
Device Name: Pocketbot
MAC Address: B8:27:EB:04:BD:3E
RSSI: -65 dBm (or similar)
Pairable: Yes
```

**If NOT visible**:
- Try multiple scans (sometimes takes 30 seconds)
- Check if Bluetooth is ON
- Restart Bluetooth: Settings > Bluetooth > toggle OFF/ON

---

### Step 2: Use Generic BLE Scanner App

Install a generic BLE scanner app to verify independently:

**Option A: nRF Connect (Best)**
```
1. Play Store: Search "nRF Connect"
2. Install Nordic Semiconductor's nRF Connect
3. Open app
4. Tap "Scan" button
5. Wait 30 seconds
6. Look for "Pocketbot" in list
7. Tap to see full advertisement
```

**Expected to Show**:
```
Device: Pocketbot (B8:27:EB:04:BD:3E)
RSSI: -65 dBm
Advertisement data:
├─ Flags: 0x06
├─ Complete Local Name: "Pocketbot"
├─ Tx Power Level: 0
└─ Complete List of 128-bit Service UUIDs: 0000b000-0000-1000-8000-00805f9b34fb
```

**Option B: BLE Scanner**
```
1. Play Store: Search "BLE Scanner"
2. Install by Bluepixel Technologies
3. Same procedure as above
```

---

## PHASE 4: Check Buddy Companion Scan Filter

### View Current Scan Filter

```bash
# On Windows, examine BleManager.kt
code "C:\RAS AI V4\buddy-companion\app\src\main\java\com\pocketbot\companion\ble\BleManager.kt"
```

**Find this section** (around line 110-120):
```kotlin
fun startScanning() {
    val POCKETBOT_SERVICE_UUID = UUID.fromString("0000B000-0000-1000-8000-00805F9B34FB")
    
    val scanFilter = ScanFilter.Builder()
        .setServiceUuid(ParcelUuid(POCKETBOT_SERVICE_UUID))
        .build()
    
    val scanSettings = ScanSettings.Builder()
        .setScanMode(ScanSettings.SCAN_MODE_LOW_LATENCY)
        .build()
    
    bluetoothLeScanner.startScan(listOf(scanFilter), scanSettings, scanCallback)
}
```

**Critical Check**:
- UUID in code: `0000B000-0000-1000-8000-00805F9B34FB`
- UUID on Pi advertisement: `0000b000-0000-1000-8000-00805f9b34fb`
- **These MUST match** (case-insensitive, but same 128-bit UUID)

**If Different**:
- Update BleManager.kt UUID to match
- Rebuild app
- Reinstall on S22

---

## PHASE 5: Verification Checklist

### On Raspberry Pi Terminal 1 (hcidump):

- [ ] **hcidump shows packets**: `> 04 3E ...` stream appears
- [ ] **Packet rate**: New packet every 1-2 seconds
- [ ] **Packet structure**: Contains `02 01 06` (flags)
- [ ] **Has device name**: Contains `50 6F 63 6B 65 74 62 6F 74` (Pocketbot hex)
- [ ] **Has service UUID**: Contains `10 07 fb 34 9b 5f 80 00 00 80 00 10 00 00 b0 00 00`

### On Raspberry Pi Terminal 2 (bluetoothctl):

```bash
bluetoothctl
  scan on
  # Wait 5 seconds
  # You should see:
  # [NEW] Device B8:27:EB:04:BD:3E Pocketbot
  #       Flags: 0x06
  #       TX Power: 0x00
  #       Complete Local Name: Pocketbot
  #       Complete 128-bit Services: 0000b000-0000-1000-8000-00805f9b34fb
  scan off
```

- [ ] **Device appears**: B8:27:EB:04:BD:3E listed
- [ ] **Device name**: Shows "Pocketbot" (not unknown)
- [ ] **Service UUID**: Shows `0000b000-0000-1000-8000-00805f9b34fb`
- [ ] **Flags**: Shows `0x06` (discoverable)

### On Samsung S22 (Android Settings):

```
Settings > Bluetooth > Scan
```

- [ ] **Pocketbot appears**: In available devices list
- [ ] **MAC matches**: B8:27:EB:04:BD:3E
- [ ] **RSSI reasonable**: -50 to -75 dBm (not -100+)
- [ ] **Can tap to view**: Shows full advertisement data

### On Samsung S22 (nRF Connect or BLE Scanner App):

- [ ] **Device appears**: In scan results
- [ ] **Name correct**: "Pocketbot"
- [ ] **Service UUID visible**: `0000b000-0000-1000-8000-00805f9b34fb`
- [ ] **Can connect**: Device is connectable
- [ ] **RSSI stable**: Not fluctuating wildly

### In Buddy Companion Code (BleManager.kt):

- [ ] **Scan UUID matches**: `0000B000-0000-1000-8000-00805F9B34FB`
- [ ] **Filter has UUID**: Not using device name filter only
- [ ] **Scan mode**: LOW_LATENCY or BALANCED
- [ ] **Logging enabled**: addLog() calls present

---

## ROOT CAUSE IDENTIFICATION

Based on which checks **pass** and which **fail**, here's what it means:

### Scenario A: ALL CHECKS PASS ✅

```
✅ hcidump shows packets
✅ bluetoothctl sees Pocketbot
✅ S22 Settings sees Pocketbot
✅ nRF Connect sees Pocketbot
✅ Scan filter UUID matches
```

**Root Cause**: NOT an advertisement issue  
**Next**: Problem is in app connection logic or GATT service handlers  
**Action**: Debug BleManager.kt onScanResult() callback

---

### Scenario B: hcidump Shows Packets, But bluetoothctl Doesn't See Name ❌

```
✅ hcidump shows packets
❌ bluetoothctl shows (unknown) instead of Pocketbot
❌ S22 Settings shows (unknown)
❌ nRF Connect shows (unknown)
✅ Scan filter UUID matches
```

**Root Cause**: Device name not in advertisement  
**Solution**:
```bash
ssh bob@10.235.252.153

# Check if name is set
hciconfig hci0
# Should show: Name: 'Pocketbot'

# If not, set it
sudo hciconfig hci0 name Pocketbot

# Verify gatt_server_simple.py has correct name
grep -n "device name" /home/bob/gatt_server_simple.py
```

---

### Scenario C: bluetoothctl Sees Device, But Service UUID Missing ❌

```
✅ hcidump shows packets
✅ bluetoothctl sees Pocketbot
❌ But doesn't show service UUID 0000b000
❌ nRF Connect doesn't show service UUID
✅ Scan filter UUID matches
```

**Root Cause**: Service UUID not in advertisement  
**Solution**:
Check if gatt_server_simple.py is setting UUID in AD data:

```bash
ssh bob@10.235.252.153

# Check the AD data setup in server
grep -A 10 "AD_DATA" /home/bob/gatt_server_simple.py
# Should include: 10 07 fb 34 9b 5f 80 00 00 80 00 10 00 00 b0 00 00

# Or check ble_server.sh
grep -A 10 "AD_DATA" /home/bob/ble_server.sh
```

If UUID not in AD data, need to update server to include it.

---

### Scenario D: Phone Sees Device, But Buddy Companion Doesn't ❌

```
✅ All independent scanners see Pocketbot
✅ S22 Settings sees Pocketbot
✅ nRF Connect sees Pocketbot
✅ All UUID fields correct
❌ But Buddy Companion doesn't find it
```

**Root Cause**: Scan filter mismatch OR permissions missing  
**Check**:

1. Scan filter UUID correct?
```kotlin
// In BleManager.kt
val POCKETBOT_SERVICE_UUID = UUID.fromString("0000B000-0000-1000-8000-00805F9B34FB")
```

2. Permissions granted?
```
Settings > Apps > Buddy Companion > Permissions
✅ Bluetooth
✅ Nearby Devices
✅ Location (required for BLE scanning)
```

3. Try without UUID filter:
```kotlin
// Temporary: Scan by name instead
val scanFilter = ScanFilter.Builder()
    .setDeviceName("Pocketbot")  // Not UUID
    .build()
```

---

### Scenario E: Nothing Visible Anywhere ❌❌❌

```
❌ hcidump shows NO packets
❌ bluetoothctl shows no device
❌ S22 Settings shows nothing
❌ nRF Connect shows nothing
```

**Root Cause**: Server not advertising at all  
**Solution**:

1. Check if server is running:
```bash
ssh bob@10.235.252.153 "ps aux | grep gatt_server_simple"
```

2. If not running, start it:
```bash
ssh bob@10.235.252.153 "/home/bob/start_ble_server.sh"
sleep 5
ps aux | grep gatt_server_simple
```

3. Check if adapter is UP:
```bash
ssh bob@10.235.252.153 "hciconfig hci0"
# Should show: UP RUNNING PSCAN ISCAN
```

4. Check if advertising is enabled:
```bash
ssh bob@10.235.252.153 "bluetoothctl show | grep -E '(Discoverable|Powered)'"
# Should show:
# Discoverable: yes
# Powered: yes
```

---

## DIAGNOSTIC COMMANDS (Quick Reference)

### Quick Check (All at once):

```bash
ssh bob@10.235.252.153 "
echo '=== SERVER ===' && \
ps aux | grep gatt_server_simple | grep -v grep && \
echo '=== ADAPTER ===' && \
hciconfig hci0 | head -3 && \
echo '=== DISCOVERABLE ===' && \
bluetoothctl show | grep -E '(Discoverable|Powered)' && \
echo '=== SCAN ===' && \
timeout 5 bluetoothctl lescan 2>/dev/null | grep Pocketbot || echo 'NOT FOUND'
"
```

### Detailed hcidump:

```bash
ssh bob@10.235.252.153 "sudo hcidump -i hci0 -R" | head -50
```

### Parse Advertisement:

```bash
# Install hcitool and parse
ssh bob@10.235.252.153 "
sudo timeout 10 hcitool -i hci0 lescan --duplicates | \
grep -i pocketbot
"
```

### Full Bluetooth Info:

```bash
ssh bob@10.235.252.153 "
bluetoothctl
  info B8:27:EB:04:BD:3E
  exit
"
```

---

## NEXT STEPS

**After Completing This Diagnostic:**

1. **Run all checks** in PHASE 1-5
2. **Identify which checks FAIL**
3. **Go to ROOT CAUSE IDENTIFICATION** section
4. **Apply the solution** for your scenario
5. **Retest** using the independent scanner
6. **Then test Buddy Companion** again

---

## SUCCESS INDICATORS

### Minimum Success: ✅
- Independent scanner (nRF Connect) sees Pocketbot
- Shows service UUID 0000b000
- Shows device name "Pocketbot"
- Buddy Companion can then find it

### Full Success: ✅✅
- All above PLUS
- Buddy Companion automatically discovers and connects
- Diagnostic log shows "✅ Connected to Pocketbot"

---

**Estimated Duration**: 15-20 minutes to complete all diagnostics

**Expected Result**: Clear understanding of what's being advertised and why (or why not) Buddy Companion can't find it
