# STAGE 4: BLE DISCOVERY DEBUGGING - COMPLETE TOOLKIT
## Comprehensive Debugging Suite for Pocketbot ↔ Samsung S22 BLE Communication

---

## 🎯 WHAT'S HAPPENING?

The Pocketbot BLE GATT server is running on a Raspberry Pi, and the Buddy Companion app is installed on a Samsung S22, but **they can't discover each other over BLE**.

This toolkit provides everything you need to:
1. **Test** if discovery works (5 minutes)
2. **Debug** why discovery is broken (30+ minutes)
3. **Fix** any issues (varies by root cause)

---

## 📋 DOCUMENTATION QUICK MENU

Pick one based on what you need RIGHT NOW:

### 🚀 "I want to test discovery immediately"
→ **[TEST_DISCOVERY_NOW.md](C:/RAS%20AI%20V4/TEST_DISCOVERY_NOW.md)**
- 5-minute quick test procedure
- Copy-paste commands
- Expected vs actual results

### 🔍 "Discovery doesn't work, help me debug"
→ **[STAGE_4_DEBUG_GUIDE.md](C:/RAS%20AI%20V4/STAGE_4_DEBUG_GUIDE.md)**
- Comprehensive troubleshooting guide
- Step-by-step diagnostic procedures
- Root cause identification

### 📚 "I need a quick reference checklist"
→ **[QUICK_DEBUG_CHECKLIST.md](C:/RAS%20AI%20V4/QUICK_DEBUG_CHECKLIST.md)**
- 7-step verification checklist
- Server status checks
- Quick fixes for common issues

### 🛠️ "I need specific commands to run"
→ **[DIAGNOSTIC_TOOLKIT.md](C:/RAS%20AI%20V4/DIAGNOSTIC_TOOLKIT.md)**
- 50+ copy-paste ready commands
- Organized by component (server, app, Bluetooth)
- Complete troubleshooting decision tree

### 📊 "What's the current system status?"
→ **[STAGE_4_CURRENT_STATUS.md](C:/RAS%20AI%20V4/STAGE_4_CURRENT_STATUS.md)**
- System health overview
- Current configuration details
- Phase 2 requirements

### 🎓 "Give me the overview"
→ **[README_STAGE4_DEBUG.md](C:/RAS%20AI%20V4/README_STAGE4_DEBUG.md)**
- Problem overview
- Quick start guide
- Navigation between documents

---

## ⚡ ULTRA-QUICK START (5 MINUTES)

**On Windows Terminal:**
```bash
adb logcat -s "BleManager" "MainActivity" -v brief
```

**On Samsung S22:**
1. Open Buddy Companion
2. Wait 30-60 seconds
3. Check if "Pocketbot" appears in the diagnostic log at the bottom

**Result:**
- ✅ **If "✅ Found: Pocketbot"** → Discovery works!
- ❌ **If "❌ No devices found"** → Run TEST_DISCOVERY_NOW.md

---

## ✅ CURRENT SYSTEM STATUS

| Component | Status | Action |
|-----------|--------|--------|
| **Pocketbot Server** | ✅ RUNNING | Monitored live |
| **Bluetooth Adapter** | ✅ UP RUNNING | Ready |
| **Device Name** | ✅ "pocketbot" | Configured |
| **Discoverable Mode** | ✅ YES | Active |
| **Samsung S22** | ✅ CONNECTED | Via ADB |
| **Buddy Companion** | ✅ INSTALLED | Cleared & ready |
| **Discovery Test** | ⏳ PENDING | Awaiting execution |

**Last Verified**: 2026-12-11 23:00 UTC

---

## 🎯 SUCCESS CRITERIA

**Discovery works** when you see:

**In app Diagnostic Log:**
```
✅ BLE Manager initialized
🔍 Scanning for Pocketbot...
✅ Found: Pocketbot (B8:27:EB:04:BD:3E)
🔗 Connected
```

**In Windows Terminal (ADB Logcat):**
```
I/BleManager: 🔍 Scanning for Pocketbot...
I/BleManager: ✅ Found: Pocketbot (B8:27:EB:04:BD:3E) RSSI: -65 dBm
I/BleManager: 🔗 Connecting to Pocketbot...
I/BleManager: ✅ Connected to Pocketbot!
```

---

## 🚨 QUICK FIXES (If Discovery Fails)

Try these in order:

**1. Restart the server**
```bash
ssh bob@10.235.252.153 "/home/bob/start_ble_server.sh"
sleep 5
# Then retry the test
```

**2. Enable Bluetooth discoverable**
```bash
ssh bob@10.235.252.153 "bluetoothctl power on && bluetoothctl discoverable on"
```

**3. Enable Bluetooth on S22**
- Settings > Bluetooth > toggle ON

**4. Grant app permissions**
- Settings > Apps > Buddy Companion > Permissions > Grant Bluetooth + Location

**5. Clear and retry**
```bash
adb shell pm clear com.pocketbot.companion
adb shell am start -n com.pocketbot.companion/.MainActivity
```

If none of these work → Go to **[STAGE_4_DEBUG_GUIDE.md](C:/RAS%20AI%20V4/STAGE_4_DEBUG_GUIDE.md)**

---

## 📁 ALL FILES IN THIS TOOLKIT

```
C:\RAS AI V4\
├─ 📄 README_STAGE4_DEBUG.md           ← Navigation guide (you are here)
│
├─ 🚀 TEST_DISCOVERY_NOW.md             ← 5-minute quick test
├─ 📋 QUICK_DEBUG_CHECKLIST.md          ← Simple checklist
├─ 🛠️ DIAGNOSTIC_TOOLKIT.md             ← Command reference (50+)
├─ 🔍 STAGE_4_DEBUG_GUIDE.md            ← Deep troubleshooting
├─ 📊 STAGE_4_CURRENT_STATUS.md         ← System health
├─ 📚 STAGE_4_DEPLOYMENT_REPORT.md      ← Full implementation details
│
├─ pocketbot\
│  ├─ gatt_server_simple.py             ← Running BLE server
│  └─ ble_server.sh                     ← Startup script
│
└─ buddy-companion\
   └─ app/src/main/java/com/pocketbot/companion/
      ├─ ble\BleManager.kt              ← BLE scanning logic
      └─ MainActivity.kt                ← UI with diagnostic log
```

---

## 🔗 RECOMMENDED READING ORDER

**For First-Time Users:**
1. README_STAGE4_DEBUG.md (this file) - 5 min
2. TEST_DISCOVERY_NOW.md - 5 min
3. Run the test - 5 min
4. Report results

**For Debugging Failed Discovery:**
1. QUICK_DEBUG_CHECKLIST.md - 5 min
2. Try quick fixes - 5 min
3. STAGE_4_DEBUG_GUIDE.md - 15 min
4. Run diagnostic procedures - 20 min
5. Identify root cause
6. Apply fix

**For Reference While Working:**
- Keep DIAGNOSTIC_TOOLKIT.md open
- Copy-paste commands as needed
- Use decision tree

---

## 🎓 KEY CONCEPTS

### BLE Discovery Process
```
1. Pocketbot (Server) → Advertises itself via Bluetooth
2. S22 (Client) → Scans for devices matching criteria
3. App (BleManager) → Filters results by Service UUID
4. Result → "Found!" or "Not found"
```

### The Problem
- Server is advertising ✅
- Client is scanning ✅
- BUT they're not connecting ❌

**Why?** Could be:
- UUID mismatch
- Advertisement not reaching phone
- Scan filter too strict
- Bluetooth compatibility issue
- Permissions missing

### How We Debug
1. **Verify server is advertising** (check logs)
2. **Verify app is scanning** (check logs)
3. **Check both see each other** (check packet capture if needed)
4. **Identify mismatch** (UUID, name, properties)
5. **Fix the issue**

---

## 🔐 IMPORTANT FILES TO PRESERVE

**DO NOT MODIFY** these files without understanding the impact:
- `gatt_server_simple.py` - Running server
- `BleManager.kt` - App scanning logic
- `MainActivity.kt` - UI with diagnostics

**SAFE TO MODIFY** for testing:
- Log level in gatt_server_simple.py
- Scan filter in BleManager.kt
- Logging verbosity

---

## 📞 SUPPORT COMMANDS

**Copy these if anything goes wrong:**

```bash
# Check server is still running
ssh bob@10.235.252.153 "ps aux | grep gatt_server_simple | grep -v grep"

# Full Bluetooth status
ssh bob@10.235.252.153 "echo '=== ADAPTER ===' && hciconfig hci0 && echo '=== CONFIG ===' && bluetoothctl show | grep -E '(Name|Discoverable|Powered)'"

# View server logs
ssh bob@10.235.252.153 "tail -50 /tmp/ble_server.log"

# Restart everything
ssh bob@10.235.252.153 "sudo systemctl restart bluetooth && sleep 2 && /home/bob/start_ble_server.sh &"

# View app logs
adb logcat -s "BleManager" -v brief

# Clear and test
adb shell pm clear com.pocketbot.companion
adb shell am start -n com.pocketbot.companion/.MainActivity
```

---

## 📈 WHAT HAPPENS AFTER DISCOVERY WORKS

**Phase 2: GATT Characteristics**
- Implement read/write handlers
- Test message exchange
- Connect to backend APIs

**Phase 3: Backend Integration**
- Real device control
- State synchronization
- Error handling

**Phase 4: Production**
- Performance optimization
- Reliability hardening
- Security audit

---

## 🎯 TESTING MILESTONES

- [ ] Read TEST_DISCOVERY_NOW.md
- [ ] Start ADB logcat
- [ ] Open app on S22
- [ ] Wait 60 seconds
- [ ] Take screenshot
- [ ] Report discovery: YES / NO
- [ ] If YES → Proceed to Phase 2
- [ ] If NO → Run STAGE_4_DEBUG_GUIDE.md
- [ ] Identify root cause
- [ ] Apply fix
- [ ] Retest
- [ ] Success?

---

## 📊 TROUBLESHOOTING FLOWCHART

```
START: "Discovery doesn't work"
  ↓
Run TEST_DISCOVERY_NOW.md
  ↓
See any error messages?
  ├─ [NO] → "No devices found"
  │  └─ Run: QUICK_DEBUG_CHECKLIST.md
  │     Try: Quick fixes
  │     Still broken?
  │     └─ Run: STAGE_4_DEBUG_GUIDE.md
  │
  ├─ [YES] → "Missing permissions"
  │  └─ Fix: Grant app permissions
  │     Retry
  │
  ├─ [YES] → "Bluetooth not available"
  │  └─ Fix: Enable Bluetooth on S22
  │     Retry
  │
  └─ [YES] → Other error
     └─ Search: DIAGNOSTIC_TOOLKIT.md "Common Issues"
        Follow: Specific fix for that error
        Retry
```

---

## 🎁 WHAT YOU GET WITH THIS TOOLKIT

✅ 6 comprehensive documentation files  
✅ 50+ ready-to-use commands  
✅ Complete troubleshooting guide  
✅ Decision trees and flowcharts  
✅ System health monitoring  
✅ Root cause analysis procedures  
✅ Quick reference checklists  
✅ Command-line tool guide  

**Total time to identify issue**: 15-30 minutes  
**Total time to fix**: Varies by root cause (5-120 minutes)

---

## 🚀 NEXT STEPS

### Right Now
1. Read [TEST_DISCOVERY_NOW.md](C:/RAS%20AI%20V4/TEST_DISCOVERY_NOW.md)
2. Run the 5-minute test
3. Report if discovery works or what error you see

### If It Works ✅
- Proceed to Phase 2: Implement GATT characteristics
- Read: [STAGE_4_DEPLOYMENT_REPORT.md](C:/RAS%20AI%20V4/STAGE_4_DEPLOYMENT_REPORT.md) Phase 2 section

### If It Doesn't Work ❌
1. Try quick fixes above
2. Read [STAGE_4_DEBUG_GUIDE.md](C:/RAS%20AI%20V4/STAGE_4_DEBUG_GUIDE.md)
3. Run detailed diagnostics
4. Identify root cause
5. Apply fix
6. Retest

---

**STATUS**: 🟡 Testing Phase  
**BLOCKER**: BLE discovery not verified  
**ACTION REQUIRED**: Execute TEST_DISCOVERY_NOW.md and report results

**→ START HERE: [TEST_DISCOVERY_NOW.md](C:/RAS%20AI%20V4/TEST_DISCOVERY_NOW.md)**

---

*Last Updated: 2026-12-11*  
*Toolkit Version: 1.0*  
*Author: Copilot*  
*Reviewed: User Testing*
