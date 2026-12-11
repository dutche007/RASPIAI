# 🚀 PHASE 6 STAGE 4 - QUICK START CARD

## Status
✅ Stages 1-3 Complete  
🔵 Stage 4 Ready to Execute  
⏳ Stage 5 Pending  

---

## What You Need
- [ ] Samsung S22 phone
- [ ] USB cable (for adb)
- [ ] Raspberry Pi with Pocketbot
- [ ] APK: `C:\RAS AI V4\buddy-companion\app\build\outputs\apk\debug\app-debug.apk`

---

## Quick Checklist (45 minutes)

### 1️⃣ Install APK (5 min)
```bash
# Windows/Mac/Linux
adb devices                    # Check phone is listed
adb install -r "C:\RAS AI V4\buddy-companion\app\build\outputs\apk\debug\app-debug.apk"
# Should show: Success
```

### 2️⃣ Launch App (2 min)
```
On S22:
1. Open Buddy Companion app
2. Grant Location permission → "Allow all the time"
3. Grant other permissions → "Allow"
4. Wait for main screen
```

### 3️⃣ Start GATT Server (2 min)
```bash
# On Raspberry Pi
ssh pi@pocketbot
cd ~/pocketbot
python3 gatt_server.py
# Wait for: [BLE] Ready for advertising on hci0
# Keep this running!
```

### 4️⃣ Connect Phone (3 min)
```
On S22 (in Buddy app):
1. Tap [SCAN] button
2. Wait 3-5 seconds
3. See "🔵 Service B000"
4. Auto-connects
5. See "🎉 Ready for communication"
```

### 5️⃣ Run Tool Tests (30 min)
```bash
# On NEW terminal (keep GATT server running in first terminal)
ssh pi@pocketbot

# Test 1: Device Info (5 min)
python3 ~/phase6_complete_test.py --tool get_device_info
# Expect: Response time <500ms, model=SM-S918B

# Test 2: Battery Level (5 min)
python3 ~/phase6_complete_test.py --tool get_battery_level
# Expect: Response time <500ms, realistic % (not 0 or 100)

# Test 3: Location (10 min - slowest)
# First: Enable Location on S22, optionally open Maps for 10s
python3 ~/phase6_complete_test.py --tool get_location
# Expect: Response time <5s, real coordinates OR error (acceptable)

# Test 4: Network Info (5 min)
python3 ~/phase6_complete_test.py --tool get_network_info
# Expect: Response time <500ms, reflects actual phone state
```

### 6️⃣ Verify All Passed (3 min)
```bash
# Check test log
cat ~/pocketbot/phase6_test_results.log

# Should show:
# ✅ PASS | get_device_info
# ✅ PASS | get_battery_level
# ✅ PASS | get_location
# ✅ PASS | get_network_info
# TOTAL: 4/4 tests passed
```

---

## What's Being Tested

| Tool | Purpose | Expect |
|------|---------|--------|
| **get_device_info** | Phone model, OS, etc | SM-S918B, Android 15 |
| **get_battery_level** | Battery %, status | Real %, CHARGING/DISCHARGING |
| **get_location** | GPS coordinates | Real lat/long OR error |
| **get_network_info** | WiFi/mobile status | Reflects actual phone state |

---

## Success Criteria

```
✅ Tool 1: Response with correct S22 model
✅ Tool 2: Response with realistic battery %
✅ Tool 3: Real location OR clear error message
✅ Tool 4: Response matching actual phone state
✅ All responses within timeout
✅ All response IDs match request IDs
✅ No BLE disconnects
✅ No app crashes
```

If **ALL PASS** → **STAGE 4 PASSED** → Proceed to Stage 5

---

## Common Issues

| Issue | Fix |
|-------|-----|
| "adb not found" | Download Android SDK Platform-Tools |
| "device not found" | Check USB cable, enable USB debugging on S22 |
| "No service found" | Restart GATT server on Pi |
| "Response timeout" | Phone disconnected; tap [SCAN] to reconnect |
| "Permission denied" | Settings → Apps → Buddy → Permissions → Allow all |
| "No location" | Turn on Location in Settings, optionally open Maps |

---

## Detailed Guides

📄 **Full execution guide:** [PHASE_6_STAGE_4_EXECUTION_GUIDE.md](PHASE_6_STAGE_4_EXECUTION_GUIDE.md)  
📄 **Testing plan with expected JSON:** [PHASE_6_VERIFICATION_STAGE_4_TESTING_PLAN.md](PHASE_6_VERIFICATION_STAGE_4_TESTING_PLAN.md)  
📄 **Checkpoint summary:** [PHASE_6_CHECKPOINT_STAGE4_READY.md](PHASE_6_CHECKPOINT_STAGE4_READY.md)

---

## After Stage 4 Passes ✅

If all 4 tools pass Stage 4:

1. Save test log: `cp ~/pocketbot/phase6_test_results.log ~/pocketbot_stage4_results.log`
2. Document performance metrics
3. Proceed to **Stage 5 (Gemini Integration)**

---

## Command Cheat Sheet

```bash
# View test results
cat ~/pocketbot/phase6_test_results.log

# View Android logs while testing
adb logcat | grep ToolRequestHandler

# Check GATT server still running
ps aux | grep gatt_server.py

# View Python output from tests
tail -f ~/pocketbot/phase6*.log

# Restart app on phone
adb shell am force-stop com.pocketbot.companion
adb shell am start -n com.pocketbot.companion/com.pocketbot.companion.MainActivity
```

---

## Timeline

- **Setup:** 5 minutes
- **Tool 1 (DeviceInfo):** 5-10 minutes
- **Tool 2 (Battery):** 5-10 minutes
- **Tool 3 (Location):** 10-15 minutes (GPS slowest)
- **Tool 4 (Network):** 5-10 minutes
- **Verification:** 3-5 minutes

**Total: 45 minutes**

---

## Key Files

🔧 **Test Framework:** `phase6_complete_test.py`  
📋 **Execution Guide:** `PHASE_6_STAGE_4_EXECUTION_GUIDE.md`  
📝 **Test Plan:** `PHASE_6_VERIFICATION_STAGE_4_TESTING_PLAN.md`  
✅ **Status:** `PHASE_6_VERIFICATION_REPORT_STAGES_1_TO_3.md`  
🔗 **Checkpoint:** `PHASE_6_CHECKPOINT_STAGE4_READY.md`

---

## Git Status

```
Latest: 8d61f1f (Checkpoint: Stage 4 Ready)
Branch: main
Remote: origin/main (up-to-date)
```

---

**🟢 Code is production-ready. Hardware testing in progress.**

**Next: Follow execution guide, run tests, report results.**
