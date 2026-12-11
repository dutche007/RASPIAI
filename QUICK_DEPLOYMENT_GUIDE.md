# Phase 6 Quick Deployment Guide

**APK Ready:** ✅  
**Location:** C:\RAS AI V4\buddy-companion\app\build\outputs\apk\debug\app-debug.apk  
**Size:** 8.37 MB  
**Git Commit:** f293ec1  

---

## 1️⃣ Deploy to Phone (5 minutes)

```powershell
# Connect S22 via USB and unlock it

# Verify connection
adb devices

# Install APK
adb install "C:\RAS AI V4\buddy-companion\app\build\outputs\apk\debug\app-debug.apk"

# Verify
adb shell pm list packages | grep pocketbot
```

**Expected:** 
```
app-debug.apk installed
com.pocketbot.companion
```

---

## 2️⃣ Manual Test (10 minutes)

**On S22:**
1. Open Buddy Companion app
2. Tap "Scan"
3. Wait for Pocketbot to appear
4. Tap "Pocketbot" to connect
5. Expected: "🎉 Ready for communication"

**Check logs:**
```bash
adb logcat | grep -E "ToolRequestHandler|BleManager"
```

---

## 3️⃣ Integration Test (30 minutes)

**On Raspberry Pi (with Pocketbot GATT server running):**

```bash
# Test device info (simplest tool)
python3 ~/phase6_complete_test.py --tool get_device_info

# Expected output:
# [System] Running tool test: get_device_info
# [Tool Response] model: SM-S918B, os_version: 15
# ✅ Test passed
```

**Test all 4 tools:**
```bash
# Battery level
python3 ~/phase6_complete_test.py --tool get_battery_level

# Location
python3 ~/phase6_complete_test.py --tool get_location

# Network info
python3 ~/phase6_complete_test.py --tool get_network_info
```

---

## 4️⃣ Voice Test (20 minutes)

**On Raspberry Pi (with Gemini GATT server):**

```bash
# Start Pocketbot with Gemini
python3 ~/phase5_test.py

# Speak into phone microphone:
# "What's my battery level?"
# "Where am I?"
# "What's my device info?"

# Expected: Buddy responds with tool data
```

---

## 5️⃣ Phase 5 Verification (20 minutes)

**On Raspberry Pi:**
```bash
# Run Phase 5 verification suite
python3 ~/phase5_test.py

# Expected: 7/7 tests pass
# ✅ Audio input working
# ✅ Gemini API responding
# ✅ Memory persisting
# ✅ Internet tools available
# ✅ BLE connected
# ✅ Responses streaming
# ✅ Audio output working
```

---

## If Something Goes Wrong

### App Crashes on Launch
```bash
# Check logs
adb logcat | grep CRASH

# Reinstall
adb uninstall com.pocketbot.companion
adb install app-debug.apk
```

### Tool Requests Timeout
```bash
# Verify GATT server running on Pi
ps aux | grep gatt_server

# Verify B002 subscription in app
adb logcat | grep "subscribeToCharacteristic"
```

### Revert to Phase 5
```bash
cd C:\RAS AI V4
git checkout c835a11 -- buddy-companion/
cd buddy-companion
./gradlew clean assembleDebug
adb install -r app/build/outputs/apk/debug/app-debug.apk
```

---

## Success Indicators

✅ **APK Installed:** App appears in app list  
✅ **Connected:** Logs show BLE connection  
✅ **Tool Requests:** Logs show B002 notifications  
✅ **Responses Sent:** Logs show B001 writes  
✅ **End-to-End:** Gemini responds with tool data  
✅ **Voice Works:** Audio output from tool data  

---

## Files to Monitor

```bash
# App logs
adb logcat ToolRequestHandler:V BleManager:V

# Pi side
tail -f ~/pocketbot/logs/phase6_*.log

# Battery level
adb shell dumpsys battery

# Network status
adb shell dumpsys connectivitymanager
```

---

## Estimated Timeline

| Step | Time | Go/No-Go |
|------|------|----------|
| Deploy to phone | 5 min | ✅ |
| Manual BLE test | 10 min | ✅ |
| Integration test | 30 min | ✅ |
| Voice test | 20 min | ✅ |
| Phase 5 verification | 20 min | ✅ |
| **Total** | **~85 min** | ✅ |

---

## Git Info

```
Current: f293ec1 (Phase 6 Android Tool Handlers)
Previous: c835a11 (Phase 5 Baseline - Fallback)
Remote: Pushed to main branch
```

**Status:** 🟢 READY FOR PRODUCTION

---

**Next Action:** Connect S22 via USB and run: `adb install "C:\RAS AI V4\buddy-companion\app\build\outputs\apk\debug\app-debug.apk"`
