# 🚀 QUICK START: BLE Diagnostic - What to Do Next

**You are here**: Discovery failing, root cause unknown  
**Goal**: Identify exactly what's broken in 10 minutes  
**Outcome**: Specific fix ready to apply

---

## DO THIS NOW (3 steps)

### 1️⃣ Read This File (2 min)
📄 [EXECUTE_NOW_BLE_VERIFY.md](C:/RAS%20AI%20V4/EXECUTE_NOW_BLE_VERIFY.md)

This tells you exactly what commands to run and what output to expect.

### 2️⃣ Set Up 5 Things in Parallel (5 min)

**Terminal 1 - SSH to Pi, Packet Capture**:
```bash
ssh bob@10.235.252.153
sudo hcidump -i hci0 -R
```
👉 Keep this running. You should see continuous hex output.

**Terminal 2 - SSH to Pi, Scan Check**:
```bash
ssh bob@10.235.252.153
bluetoothctl
  scan on
  # Wait 5 seconds
  # Look for: [NEW] Device B8:27:EB:04:BD:3E Pocketbot
  scan off
  exit
```
👉 Does "Pocketbot" appear? Note YES/NO.

**Terminal 3 - SSH to Pi, UUID Check**:
```bash
ssh bob@10.235.252.153
bluetoothctl
  info B8:27:EB:04:BD:3E
  exit
```
👉 Look for lines with "Name:" and "UUID:". Screenshot or note them.

**Terminal 4 - On S22 Phone**:
1. Open Play Store
2. Install **nRF Connect** app
3. Open app
4. Tap **Scan** button
5. Wait 15 seconds
6. Look for "Pocketbot" in list
👉 Does it appear? Does it show service UUID? Note YES/NO.

**Terminal 5 - On Windows**:
```powershell
# Open this file in VS Code
code "C:\RAS AI V4\buddy-companion\app\src\main\java\com\pocketbot\companion\ble\BleManager.kt"

# Search for: setServiceUuid
# Should show: 0000B000-0000-1000-8000-00805F9B34FB
```
👉 Just verify the UUID is correct (it should be).

### 3️⃣ Fill in This Checklist (2 min)

```
TERMINAL 1 (hcidump):
  [ ] Showing output? YES / NO
  
TERMINAL 2 (bluetoothctl scan):
  [ ] "Pocketbot" appears? YES / NO
  [ ] Shows as "(unknown)"? YES / NO
  
TERMINAL 3 (bluetoothctl info):
  [ ] Name: Pocketbot? YES / NO
  [ ] UUID: 0000b000...? YES / NO
  
TERMINAL 4 (nRF Connect on S22):
  [ ] Pocketbot appears? YES / NO
  [ ] Shows service UUID? YES / NO
  
TERMINAL 5 (Code review):
  [ ] UUID is 0000B000-0000-1000-8000-00805F9B34FB? YES / NO
```

---

## WHAT YOUR RESULTS MEAN

### ✅ ALL YES
Device is advertising perfectly → Problem is **in app logic**
- Next step: Debug why app isn't receiving scan results

### ❌ hcidump shows NO packets
Server isn't advertising → Start server
```bash
ssh bob@10.235.252.153
/home/bob/start_ble_server.sh
```

### ❌ No device name shown
Name missing from advertisement → Fix:
```bash
ssh bob@10.235.252.153
sudo hciconfig hci0 name Pocketbot
/home/bob/start_ble_server.sh
```

### ❌ No service UUID visible
UUID missing from advertisement → Edit [gatt_server_simple.py](C:/RAS%20AI%20V4/pocketbot/gatt_server_simple.py)
- Or alternative: Use ble_server.sh which has UUID built-in

---

## KEY INSIGHT

**The app doesn't just search for "Pocketbot"**

```kotlin
// App filter is STRICT:
val scanFilter = ScanFilter.Builder()
    .setServiceUuid(ParcelUuid(POCKETBOT_SERVICE_UUID))  // ← UUID REQUIRED
    .build()

// UUID = 0000B000-0000-1000-8000-00805F9B34FB
```

**This means the Pi MUST advertise this UUID** or the app won't see it.

---

## QUICK REFERENCE

| Check | Tool | Command |
|-------|------|---------|
| Is server running? | SSH | `ps aux \| grep gatt_server_simple` |
| Are packets flowing? | SSH | `sudo hcidump -i hci0 -R` |
| What's being advertised? | SSH | `bluetoothctl scan on` |
| Full advertisement details? | SSH | `bluetoothctl info B8:27:EB:04:BD:3E` |
| Can independent scanner find it? | S22 | nRF Connect app |
| Does app UUID match? | Windows | View BleManager.kt |

---

## LIKELY SCENARIO

**Most probable** (60%): 
- Pi is advertising "Pocketbot" name ✅
- But NOT the service UUID ❌
- Buddy Companion's strict filter rejects it

**How to verify**:
1. Run nRF Connect on S22
2. If it shows "Pocketbot" but no UUID → This is your problem
3. Fix: Enable UUID in advertisement on Pi

---

## TIME BREAKDOWN

- Read guide: 5 min
- Set up terminals: 5 min
- Run tests: 10 min
- Identify issue: 2 min
- Apply fix: 5-15 min
- **Total: 30-45 minutes**

---

## FILES TO REFERENCE

📌 **Main Guide**: [EXECUTE_NOW_BLE_VERIFY.md](C:/RAS%20AI%20V4/EXECUTE_NOW_BLE_VERIFY.md)  
📌 **Detailed Ref**: [DIAGNOSTIC_BLE_ADVERTISEMENT.md](C:/RAS%20AI%20V4/DIAGNOSTIC_BLE_ADVERTISEMENT.md)  
📌 **Status**: [CHECKPOINT_DIAGNOSTIC_READY.md](C:/RAS%20AI%20V4/CHECKPOINT_DIAGNOSTIC_READY.md)  
📌 **Code**: [BleManager.kt](C:/RAS%20AI%20V4/buddy-companion/app/src/main/java/com/pocketbot/companion/ble/BleManager.kt)  
📌 **Server**: [gatt_server_simple.py](C:/RAS%20AI%20V4/pocketbot/gatt_server_simple.py)  

---

## GO! 🎯

**Next Step**: Open [EXECUTE_NOW_BLE_VERIFY.md](C:/RAS%20AI%20V4/EXECUTE_NOW_BLE_VERIFY.md) in a text editor

This diagnostic will give you a **definitive answer** about what's broken.

---

*Total effort: 10-15 minutes of actual testing*  
*Clarity: 100% - You'll know exactly what's wrong*  
*Fix time: 5-30 minutes depending on scenario*
