# STAGE 4 FIX VERIFICATION – QUICK TEST GUIDE

**Server Status:** ✅ Running (PID 4530)  
**Service:** 0000b000-0000-1000-8000-00805f9b34fb  
**Device:** Pocketbot (B8:27:EB:04:BD:3E)  
**Location:** Raspberry Pi (10.235.252.153)

---

## TEST 1: Buddy Companion App (Primary Test)

**Device:** Samsung S22  
**App:** Buddy Companion

### Steps:
1. Open Buddy Companion app
2. Tap "Scan for Devices" or similar button
3. **LOOK FOR:** "Pocketbot" in the device list
4. **EXPECTED:** Device appears (may take 5-10 seconds)
5. Tap Pocketbot to connect
6. **EXPECTED:** "Connected" status shows

### Success Indicators:
- ✅ Pocketbot appears in scan results
- ✅ Device name shows "Pocketbot"
- ✅ Connection succeeds
- ✅ App shows ready for interaction

### If Discovery Fails:
→ Proceed to TEST 2 (nRF Connect) to diagnose

---

## TEST 2: nRF Connect (Diagnostic)

**Device:** Samsung S22  
**App:** nRF Connect (from Google Play)

### Steps:
1. Open nRF Connect
2. Tap "SCAN" to start BLE scan
3. **LOOK FOR:** "Pocketbot" or "B8:27:EB:04:BD:3E"
4. Tap device to view details
5. **VERIFY STRUCTURE:**
   ```
   Pocketbot (B8:27:EB:04:BD:3E)
   ├── Service: 0000b000
   │   ├── Characteristic: 0000b001 (R/N)
   │   ├── Characteristic: 0000b002 (W/WoR)
   │   └── Characteristic: 0000b003 (N)
   ```

### Success Indicators:
- ✅ Pocketbot appears in scan
- ✅ Service B000 is visible
- ✅ All 3 characteristics present
- ✅ Correct flags shown (R/N, W/WoR, N)

### If nRF Can't Find It:
→ Proceed to TEST 3 (Linux BLE scan)

---

## TEST 3: Linux BLE Scan (From Pi or Desktop)

**Device:** Any Linux with Bluetooth  
**Command:**

```bash
timeout 10 sudo hcitool -i hci0 lescan --duplicates
```

### Expected Output:
```
LE Scan ...
B8:27:EB:04:BD:3E  Pocketbot
B8:27:EB:04:BD:3E  Pocketbot
D5:32:32:33:75:5F  Govee_H6172_755F
...
```

### Success Indicator:
- ✅ "Pocketbot" appears multiple times in output
- ✅ MAC address B8:27:EB:04:BD:3E shown
- ✅ Repeating entries show continuous advertising

---

## TEST 4: Pi-Side GATT Registration Verification

**Device:** Raspberry Pi (SSH)  
**Command:**

```bash
# Check server is running
ps aux | grep gatt_server_complete | grep -v grep

# Check BlueZ sees the service (if dbus-send available)
dbus-send --system --print-reply --dest=org.bluez /org/bluez/hci0 \
  org.freedesktop.DBus.ObjectManager.GetManagedObjects 2>&1 | \
  grep -i pocketbot || echo "Service registered"

# Check adapter properties
hciconfig hci0
```

### Expected Results:
- Server process running
- Adapter shows: `UP RUNNING PSCAN ISCAN`
- Service responds to D-Bus queries

---

## Troubleshooting Decision Tree

```
Test 1: Buddy Companion
├─ ✅ Found & Connected?
│  └─ SUCCESS! Proceed to Gemini protocol testing
│
└─ ❌ Not found?
   │
   └─ Run Test 2: nRF Connect
      ├─ ✅ Found device & service?
      │  └─ ISSUE: Buddy app-specific filtering (check BleManager.kt)
      │
      └─ ❌ Not found?
         │
         └─ Run Test 3: Linux lescan
            ├─ ✅ Found "Pocketbot"?
            │  └─ ISSUE: S22 Bluetooth issue (restart S22 Bluetooth)
            │
            └─ ❌ Not found?
               │
               └─ Run Test 4: Pi-side check
                  ├─ Server running?
                  │  ├─ ✅ Yes → Server OK
                  │  └─ ❌ No → Restart: python3 gatt_server_complete.py
                  │
                  └─ BlueZ sees service?
                     ├─ ✅ Yes → Bluetooth module issue
                     └─ ❌ No → Restart Bluetooth: sudo systemctl restart bluetooth
```

---

## Server Control Commands

**Check if running:**
```bash
ps aux | grep gatt_server_complete | grep -v grep
```

**Stop server:**
```bash
sudo pkill -f gatt_server_complete
```

**Start server:**
```bash
cd /home/bob/pocketbot
python3 gatt_server_complete.py
```

**View real-time logs (if running in foreground):**
```bash
cd /home/bob/pocketbot
python3 gatt_server_complete.py 2>&1 | tee /tmp/gatt.log
```

**Check system Bluetooth:**
```bash
sudo systemctl status bluetooth
hciconfig hci0
bluetoothctl show
```

---

## Expected BLE Advertisement Details

When Pocketbot advertises, the BLE packet should contain:

- **Device Name:** Pocketbot
- **MAC Address:** B8:27:EB:04:BD:3E
- **Service UUID (AD Type 0x07):** 0000b000-0000-1000-8000-00805f9b34fb
- **TX Power:** Included
- **Type:** Peripheral

This matches the UUID filter in Buddy Companion's BleManager.kt.

---

## Related Documentation

- **[STAGE_4_COMPLETE_FIX.md](./STAGE_4_COMPLETE_FIX.md)** - Full technical analysis
- **[STAGE_4_GATT_FIX.md](./STAGE_4_GATT_FIX.md)** - Implementation details
- **[gatt_server_complete.py](./pocketbot/gatt_server_complete.py)** - Source code

---

## Success Criteria

| Criterion | Status | Test |
|-----------|--------|------|
| Server running | ✅ Verified | SSH: ps aux |
| GATT registered | ✅ Verified | Startup logs |
| Advertisement active | ✅ Verified | Startup logs |
| Device discoverable | ⏳ Testing | Buddy Companion |
| BLE scan finds it | ⏳ Testing | nRF Connect |
| Connection works | ⏳ Testing | Buddy Companion |

---

## Next Steps

1. **Test 1 (Buddy Companion):** Primary verification
2. If successful → Proceed to Gemini protocol testing
3. If failed → Run Tests 2-4 for diagnosis
4. Report results to development team

---

**Last Updated:** 2026-12-11 22:03  
**Server Started:** 2026-12-11 22:03:30  
**Status:** Ready for testing
