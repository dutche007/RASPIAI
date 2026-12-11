# STAGE 4: BLE DISCOVERY DEBUGGING - START HERE

**Current Date**: 2026-12-11  
**Project**: Pocketbot BLE Communication System  
**Goal**: Debug and fix BLE device discovery issue on Samsung S22

---

## 🎯 THE PROBLEM

**What's happening**: The Samsung S22 Buddy Companion app cannot discover the Pocketbot BLE device running on the Raspberry Pi.

**What we've verified**:
- ✅ Pocketbot BLE server is running (PID 1782)
- ✅ Bluetooth adapter on Pi is UP and RUNNING
- ✅ Device is discoverable and named "Pocketbot"
- ✅ Android app is installed and has permissions
- ✅ ADB connection is working

**What we don't know yet**:
- ❓ Why the app doesn't find the device
- ❓ Is it a server advertising issue?
- ❓ Is it an app scan filter issue?
- ❓ Is it a Bluetooth compatibility issue?

---

## 📚 DOCUMENTATION GUIDE

**Choose based on your situation:**

| Document | Purpose | When to Use |
|----------|---------|------------|
| **[TEST_DISCOVERY_NOW.md](C:/RAS%20AI%20V4/TEST_DISCOVERY_NOW.md)** | 5-minute discovery test | You want to test immediately |
| **[QUICK_DEBUG_CHECKLIST.md](C:/RAS%20AI%20V4/QUICK_DEBUG_CHECKLIST.md)** | Quick reference checklist | You want a simple step-by-step |
| **[DIAGNOSTIC_TOOLKIT.md](C:/RAS%20AI%20V4/DIAGNOSTIC_TOOLKIT.md)** | Complete command reference | You need specific commands |
| **[STAGE_4_DEBUG_GUIDE.md](C:/RAS%20AI%20V4/STAGE_4_DEBUG_GUIDE.md)** | Detailed troubleshooting guide | Discovery failed, need deep debugging |
| **[STAGE_4_CURRENT_STATUS.md](C:/RAS%20AI%20V4/STAGE_4_CURRENT_STATUS.md)** | System health overview | You want current status |
| **[STAGE_4_DEPLOYMENT_REPORT.md](C:/RAS%20AI%20V4/STAGE_4_DEPLOYMENT_REPORT.md)** | Full implementation details | You need technical background |

---

## ⏱️ QUICK START (5 MINUTES)

### 1. Start Logging
Open a PowerShell terminal and run:
```powershell
adb logcat -s "BleManager" "MainActivity" -v brief
```
Keep this running.

### 2. Test on Phone
On your Samsung S22:
1. Open **Buddy Companion** app
2. Wait 30 seconds
3. Look for "Pocketbot" in the diagnostic log at the bottom
4. Take a screenshot

### 3. Report Results
Based on what you see:
- ✅ **If "✅ Found: Pocketbot" appears** → Discovery works!
- ❌ **If "❌ No devices found" appears** → Go to [Troubleshooting](#troubleshooting) below

---

## 🔧 IF DISCOVERY WORKS ✅

Congratulations! Now proceed to **Phase 2: GATT Characteristics**

Next steps:
1. Implement read/write handlers in BleManager.kt
2. Add characteristic value handlers
3. Test message exchange over BLE
4. Connect to backend APIs

---

## 🚨 IF DISCOVERY DOESN'T WORK ❌

### Quick Fixes (Try These First)

**1. Check if server is still running**
```powershell
ssh bob@10.235.252.153 "ps aux | grep gatt_server_simple | grep -v grep"
```
If nothing, restart: `ssh bob@10.235.252.153 "/home/bob/start_ble_server.sh"`

**2. Check if Bluetooth is on**
```powershell
ssh bob@10.235.252.153 "bluetoothctl show | grep Discoverable"
```
If `Discoverable: no`, run: `ssh bob@10.235.252.153 "bluetoothctl discoverable on"`

**3. Check if phone Bluetooth is on**
On S22: Settings > Bluetooth > turn ON

**4. Check app permissions**
On S22: Settings > Apps > Buddy Companion > Permissions > Grant Bluetooth + Location

**5. Clear and retry**
```powershell
adb shell pm clear com.pocketbot.companion
adb shell am start -n com.pocketbot.companion/.MainActivity
```

### If Quick Fixes Don't Work

Go to **[STAGE_4_DEBUG_GUIDE.md](C:/RAS%20AI%20V4/STAGE_4_DEBUG_GUIDE.md)** and follow the troubleshooting section.

---

## 💾 FILES YOU'LL NEED

### Server Files (on Raspberry Pi)
- **gatt_server_simple.py** - Currently running BLE server
- **ble_server.sh** - Startup/monitoring script
- **start_ble_server.sh** - Quick restart script

### App Files (on Samsung S22)
- **BleManager.kt** - BLE scanning logic
- **MainActivity.kt** - App UI with diagnostic log

### Documentation (on this machine)
- **STAGE_4_CURRENT_STATUS.md** - Current system state
- **DIAGNOSTIC_TOOLKIT.md** - Command reference
- **STAGE_4_DEBUG_GUIDE.md** - Detailed troubleshooting

---

## 🎓 HOW THIS DEBUGGING WORKS

**The System:**
```
Raspberry Pi (Pocketbot)              Samsung S22 (Buddy Companion)
    ↓                                        ↓
    ├─ GATT Server                          ├─ BleManager.kt
    │  Running: gatt_server_simple.py       │  Scans for UUID 0000B000
    │  Advertises: "Pocketbot"              │  
    │  Service UUID: 0000B000...            ├─ MainActivity.kt
    │                                       │  Shows diagnostic log
    └─ Bluetooth Adapter (hci0)             │
       Name: pocketbot                      └─ BluetoothLeScanner
       Discoverable: yes                       Calls scanCallback when device found
       Powered: yes
                           ↕
                    BLE Scan Filter
                (If UUID doesn't match → no discovery)
```

**The Test Loop:**
1. **Server**: Pocketbot BLE server advertises itself
2. **Phone**: App scans for devices with matching UUID
3. **Result**: If UUID matches → "✅ Found" | If not → "❌ Not found"
4. **Fix**: Either fix server advertising or change app scan filter

---

## 🔍 WHAT EACH DOCUMENT COVERS

### TEST_DISCOVERY_NOW.md
- 5-minute test procedure
- What to look for
- Quick fixes for common issues
- Expected vs actual results

### QUICK_DEBUG_CHECKLIST.md
- 7-step checklist
- Server status checks
- Android status checks
- Recovery commands

### DIAGNOSTIC_TOOLKIT.md
- 50+ copy-paste commands
- Complete command reference
- Decision tree for troubleshooting
- Performance benchmarks

### STAGE_4_DEBUG_GUIDE.md
- In-depth debugging guide
- Multiple testing methods (ADB, app UI, SSH)
- Explanation of each log line
- Root cause analysis techniques

### STAGE_4_CURRENT_STATUS.md
- Current system health
- Configuration details
- File locations
- Phase 2 requirements

### STAGE_4_DEPLOYMENT_REPORT.md
- Full implementation details
- Architecture explanation
- Testing instructions
- Troubleshooting from first principles

---

## 🚀 RECOMMENDED WORKFLOW

### For First-Time Testing
1. Read [TEST_DISCOVERY_NOW.md](C:/RAS%20AI%20V4/TEST_DISCOVERY_NOW.md) (5 min read)
2. Run the test (5 min execution)
3. Report results

### If Discovery Fails
1. Try quick fixes above (5 min)
2. If still broken, read [STAGE_4_DEBUG_GUIDE.md](C:/RAS%20AI%20V4/STAGE_4_DEBUG_GUIDE.md) (10 min read)
3. Run detailed diagnostics (10 min execution)
4. Identify root cause
5. Apply fix

### For Reference While Working
- Keep [DIAGNOSTIC_TOOLKIT.md](C:/RAS%20AI%20V4/DIAGNOSTIC_TOOLKIT.md) open
- Copy-paste commands as needed
- Refer to decision tree

---

## 📊 SYSTEM STATUS AT A GLANCE

```
POCKETBOT SERVER         ✅ RUNNING (PID 1782)
Bluetooth Adapter        ✅ UP RUNNING
Device Name              ✅ "pocketbot"
Discoverable Mode        ✅ YES (180s timeout)
Power State              ✅ ON

SAMSUNG S22 APP          ✅ INSTALLED
ADB Connection           ✅ CONNECTED (R5CW12Y3PSE)
Bluetooth                ⚠️  CHECK WITH: Settings > Bluetooth
Permissions              ⚠️  CHECK WITH: Settings > Apps > Companion

DISCOVERY TEST           ❓ PENDING
Current Status           ⏳ Ready for testing
```

---

## ✅ CHECKLIST: BEFORE YOU START TESTING

- [ ] Read this file
- [ ] Read [TEST_DISCOVERY_NOW.md](C:/RAS%20AI%20V4/TEST_DISCOVERY_NOW.md)
- [ ] Verify you have PowerShell/terminal open
- [ ] Verify ADB can connect to phone
- [ ] Verify SSH can connect to Pi (bob@10.235.252.153)
- [ ] Have Samsung S22 unlocked and ready
- [ ] Clear app data: `adb shell pm clear com.pocketbot.companion`

---

## 🎯 SUCCESS CRITERIA

**Discovery works** = You see:
```
App logs show:
✅ Scanning for Pocketbot...
✅ Found: Pocketbot (B8:27:EB:04:BD:3E) RSSI: -65 dBm
✅ Connecting...
✅ Connected!
```

---

## 🆘 IF YOU GET STUCK

**Use this order:**

1. Check [QUICK_DEBUG_CHECKLIST.md](C:/RAS%20AI%20V4/QUICK_DEBUG_CHECKLIST.md)
2. Try quick fixes above
3. Run commands from [DIAGNOSTIC_TOOLKIT.md](C:/RAS%20AI%20V4/DIAGNOSTIC_TOOLKIT.md)
4. Follow troubleshooting in [STAGE_4_DEBUG_GUIDE.md](C:/RAS%20AI%20V4/STAGE_4_DEBUG_GUIDE.md)
5. Report exact error messages and logs

---

## 🎓 UNDERSTANDING THE LOGS

### Good Log Lines
```
I/BleManager: 🔍 Scanning for Pocketbot...
I/BleManager: ✅ Found: Pocketbot (B8:27:EB:04:BD:3E) RSSI: -65 dBm
```

### Bad Log Lines
```
E/BleManager: ❌ Bluetooth not available
E/BleManager: ❌ Scan failed with error code: 2
I/BleManager: ⏱️ Scan timeout - no devices found
```

### Server Good
```
Step 4: Enabling discoverable mode...
✅ BLE GATT Server is Running!
Discoverable: yes
```

### Server Bad
```
ERROR: Adapter hci0 is DOWN
WARNING - Discoverable was disabled
ERROR: Command failed
```

---

## 🔄 NEXT PHASES (After Discovery Works)

**Phase 2**: GATT Characteristics
- Read/write handlers
- Message protocol
- Connection management

**Phase 3**: Backend Integration
- API endpoints
- Device control
- Real-time updates

**Phase 4**: Production Hardening
- Error handling
- Recovery mechanisms
- Performance optimization

---

**STATUS**: 🟡 Testing Phase  
**BLOCKER**: BLE discovery not verified  
**ACTION REQUIRED**: Run test and report results

**→ Next: Read [TEST_DISCOVERY_NOW.md](C:/RAS%20AI%20V4/TEST_DISCOVERY_NOW.md) and start testing!**
