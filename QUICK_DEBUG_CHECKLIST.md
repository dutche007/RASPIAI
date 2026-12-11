# QUICK DEBUG CHECKLIST - RUN THESE NOW

**Goal**: Identify where BLE discovery is breaking  
**Time Required**: 5-10 minutes  
**Expected Outcome**: Clear understanding of what's failing

---

## STEP 1: Verify Server is Running (1 minute)

**On Windows, run:**
```powershell
# Check if server is still running on Pi
ssh bob@10.235.252.153 "ps aux | grep gatt_server_simple | grep -v grep"
```

**Expected Output:**
```
bob      1782  ... python3 /home/bob/gatt_server_simple.py
```

**If you see NOTHING:**
- Server crashed! Run: `ssh bob@10.235.252.153 "/home/bob/start_ble_server.sh"`
- Wait 5 seconds
- Try the ps command again

---

## STEP 2: Check Bluetooth Adapter Status (1 minute)

**On Windows, run:**
```powershell
ssh bob@10.235.252.153 "echo '=== ADAPTER ===' && hciconfig hci0 && echo '=== DISCOVERABLE ===' && bluetoothctl show | grep -E '(Name|Discoverable|Powered)'"
```

**Expected Output:**
```
=== ADAPTER ===
hci0:   Type: Primary  Bus: UART
        BD Address: B8:27:EB:04:BD:3E  ACL MTU: 1021:8  SCO MTU: 64:1
        UP RUNNING PSCAN ISCAN 
        RX bytes:5183667 acl:2 sco:0 events:136420 errors:0
        TX bytes:50849 acl:4 sco:0 commands:351 errors:0

=== DISCOVERABLE ===
        Name: pocketbot
        Discoverable: yes
        Powered: yes
```

**If NOT as expected:**
- If `UP RUNNING` is missing → Run: `ssh bob@10.235.252.153 "sudo hciconfig hci0 up"`
- If `Discoverable: yes` is missing → Run: `ssh bob@10.235.252.153 "bluetoothctl discoverable on"`
- If `Powered: yes` is missing → Run: `ssh bob@10.235.252.153 "bluetoothctl power on"`

---

## STEP 3: Capture App Logs (2-3 minutes)

**On Windows, in a terminal:**

```bash
# Clear previous logs
adb logcat -c

# Start capturing BLE logs
adb logcat -s "BleManager" "MainActivity" "BluetoothAdapter" -v brief > ble_debug.log

# Keep this terminal open and proceed to Step 4
```

---

## STEP 4: Test on Samsung S22 (3 minutes)

**On Samsung S22:**

1. **Force stop the app:**
   - Settings > Apps > Buddy Companion > Force Stop

2. **Clear app data:**
   - Settings > Apps > Buddy Companion > Storage > Clear Cache & Data

3. **Open Buddy Companion**

4. **Wait 60 seconds** (let the app scan for devices)

5. **Check the app:**
   - Look at "Diagnostic Log" section at the bottom
   - Should show: "🔍 Scanning for Pocketbot..." and results
   - Should show: "✅ Found: Pocketbot" OR "❌ Scan timeout - no devices found"

6. **Take a screenshot** of the diagnostic log

---

## STEP 5: Stop Log Capture (1 minute)

**Back on Windows terminal:**

```bash
# Press Ctrl+C to stop the logcat capture

# View the captured logs
type ble_debug.log

# Look for lines like:
# - "Scanning for Pocketbot..."
# - "Found:" or error messages
```

---

## STEP 6: Report What You Found

**Copy-paste these results:**

### Server Status
```
Run: ssh bob@10.235.252.153 "ps aux | grep gatt_server_simple | grep -v grep"

Output:
<PASTE OUTPUT HERE>
```

### Bluetooth Status
```
Run: ssh bob@10.235.252.153 "hciconfig hci0 && bluetoothctl show | grep -E '(Name|Discoverable|Powered)'"

Output:
<PASTE OUTPUT HERE>
```

### App Logs (Last 50 lines)
```
Run: type ble_debug.log | tail -50

Output:
<PASTE OUTPUT HERE>
```

### App Diagnostic Log Screenshot
<UPLOAD SCREENSHOT HERE>

---

## DIAGNOSIS GUIDE

Based on what you find, here's what it means:

### Scenario A: Server running, Bluetooth OK, App logs show "Found: Pocketbot"
✅ **SUCCESS!** Discovery works!
- Next step: Implement GATT characteristics (Phase 2)

### Scenario B: Server running, Bluetooth OK, App logs show "Scan timeout"
❌ **Issue**: Phone can't scan properly or UUID filter too strict
- Check: Is Pocketbot advertising the service UUID?
- Try: Remove UUID filter and scan by name instead
- Fix: Update BleManager.kt to use name filter

### Scenario C: Server running, Bluetooth DOWN or DISCOVERABLE NO
❌ **Issue**: Bluetooth adapter state is wrong
- Run: `bluetoothctl power on && bluetoothctl discoverable on`
- Check: Does discoverable stay ON?
- If keeps disabling: May be a BlueZ timeout issue

### Scenario D: Server NOT running (ps shows nothing)
❌ **Issue**: Server crashed or never started
- Restart: `/home/bob/start_ble_server.sh`
- Check logs: `tail -100 /tmp/ble_server.log`
- Look for: ERROR messages that caused crash

### Scenario E: App logs show "Missing Bluetooth permissions"
❌ **Issue**: App doesn't have required permissions
- Fix: Settings > Apps > Buddy Companion > Permissions > Grant all

### Scenario F: App logs show "Bluetooth not available or disabled"
❌ **Issue**: Phone Bluetooth is OFF
- Fix: Settings > Bluetooth > Turn ON

---

## QUICK RECOVERY COMMANDS

If something is wrong, try these in order:

```bash
# Full restart of everything
ssh bob@10.235.252.153 "sudo systemctl restart bluetooth && sleep 2 && ps aux | grep gatt_server_simple"

# Or, restart just the server
ssh bob@10.235.252.153 "/home/bob/start_ble_server.sh &"

# Or, restart Bluetooth adapter
ssh bob@10.235.252.153 "sudo hciconfig hci0 up && bluetoothctl power on && bluetoothctl discoverable on"
```

---

**TIMER: Start now! You should have results in 10 minutes.**
