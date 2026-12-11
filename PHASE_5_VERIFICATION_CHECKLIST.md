# Phase 5 Verification Checklist - Before Phase 6 Development

**Purpose:** Ensure Phase 5 is working correctly before making ANY changes for Phase 6

**When to Use:** 
1. Before starting Phase 6 development
2. After Phase 6 changes are made
3. If issues arise during Phase 6 testing

---

## Pre-Flight Checklist (Do This First)

### On Raspberry Pi
- [ ] SSH connection works: `ssh bob@10.235.252.153`
- [ ] Python 3 available: `python3 --version` (should be 3.9+)
- [ ] Virtual environment exists: `/home/bob/pocketbot-venv`
- [ ] Requirements installed: Check `pip list` includes google-generativeai, dbus-python, PyGObject
- [ ] GEMINI_API_KEY set: `echo $GEMINI_API_KEY` (shows key, not empty)
- [ ] GEMINI_LIVE_MODEL set: `echo $GEMINI_LIVE_MODEL` (should be gemini-2.0-flash-exp)

### On Samsung S22
- [ ] Bluetooth enabled
- [ ] Location enabled
- [ ] Buddy Companion app installed
- [ ] App cache cleared (Settings → Apps → Buddy Companion → Storage → Clear Cache)

---

## Test 1: BLE GATT Server Startup (5 minutes)

### Procedure
```bash
# Terminal 1: SSH to Pi
ssh bob@10.235.252.153

# Activate venv
source ~/pocketbot-venv/bin/activate

# Start GATT server
python3 ~/pocketbot/gatt_server_complete.py
```

### Expected Output
```
✅ BLE Server Started Successfully!
✅ GATT Application Registered!
✅ Advertisement Registered!
[Adapter hci0]
Pocketbot
```

### Success Criteria
- [ ] Server starts without errors
- [ ] No "ERROR" or "FAIL" messages
- [ ] Advertisement shows "Pocketbot"
- [ ] Runs for at least 10 seconds without crashing

### If It Fails
```bash
# Check BlueZ status
sudo systemctl status bluetooth
# Should show: active (running)

# Check adapter
hciconfig hci0
# Should show: UP RUNNING

# If not running, start it
sudo systemctl restart bluetooth
# Then retry GATT server
```

---

## Test 2: Android BLE Discovery (3 minutes)

### Procedure
1. Keep GATT server running in Terminal 1
2. On Samsung S22: Open Buddy Companion app
3. Tap "Scan" button
4. Wait 5 seconds for device list

### Success Criteria
- [ ] "Pocketbot" appears in device list
- [ ] Device has RSSI value (e.g., "-45 dBm")
- [ ] No errors in app

### If It Fails
- Try again (sometimes BLE scan needs 10 seconds)
- Check if Pocketbot is highlighted
- Clear app cache and retry

---

## Test 3: BLE Connection (3 minutes)

### Procedure
1. Pocketbot still visible in scan list
2. Tap on "Pocketbot" to connect
3. Wait for connection (should show "CONNECTED")
4. Check log message on Pi

### Expected Output (Pi Side)
```
onConnect called: device path=/org/bluez/hci0/dev_[ADDRESS]
Device connected: device_path=/org/bluez/hci0/dev_[ADDRESS]
```

### Success Criteria
- [ ] App shows "CONNECTED" or "Ready for communication"
- [ ] No disconnect/reconnect loop
- [ ] Pi logs show onConnect without errors

### If It Fails
- Try disconnecting and reconnecting
- Restart app
- Restart GATT server on Pi

---

## Test 4: Phase 5 Gemini with BLE (10 minutes)

### Procedure
```bash
# Terminal 2: SSH to Pi (new connection)
ssh bob@10.235.252.153
source ~/pocketbot-venv/bin/activate

# Start Phase 5 Gemini (GATT server still running in Terminal 1)
python3 ~/phase5_test.py
```

### Expected Output
```
[System] Registered internet tools: web_search, read_webpage, news_search, weather, places_search, calculator
[System] Memory loaded: X conversations
[Gemini] Ready for voice input...
```

### Test Procedure
1. Speak naturally: "What's the weather in San Francisco?"
2. Wait for Buddy to respond (5-10 seconds)
3. Speak: "What did you just tell me?"
4. Buddy should reference the previous answer

### Success Criteria
- [ ] Microphone captures speech
- [ ] Gemini processes request
- [ ] Weather tool executes
- [ ] Response is spoken back
- [ ] Memory works (second question references first)
- [ ] No crashes
- [ ] Phone stays connected during conversation

### If It Fails
```bash
# Check audio input
arecord -l
# Should show: device "default" or "plughw:0,0"

# Test microphone
arecord -q -D plughw:0,0 -f S16_LE -r 16000 -c 1 -t raw test.wav
# Speak for 2 seconds, Ctrl+C
aplay test.wav
# Should play back your voice

# Check GEMINI_API_KEY
echo $GEMINI_API_KEY
# Should output your API key (not empty)
```

---

## Test 5: BLE Characteristic Discovery (3 minutes)

### On Phone (Buddy Companion App)
1. App should show "CONNECTED"
2. If app displays discovered services:
   - [ ] Service B000 visible
   - [ ] Characteristics B001, B002, B003 visible
   - [ ] No errors

### On Pi (Terminal - optional diagnostic)
```bash
# While Gemini is running, check in another terminal
python3 ~/pocketbot/stage5_ble_diagnostics.py
```

### Expected Output
```
✅ BlueZ service running
✅ Adapter hci0 UP
✅ D-Bus connection OK
✅ GATT application registered
✅ Service B000 found
✅ Characteristics B001, B002, B003 found
```

### Success Criteria
- [ ] All checks pass
- [ ] No "FAILED" or "NOT FOUND" messages

---

## Test 6: Phone Disconnect & Reconnect (3 minutes)

### Procedure
1. Gemini still running in Terminal 2
2. On Phone: Tap "Disconnect"
3. Wait 2 seconds
4. Tap "Scan" and reconnect
5. Continue the conversation with Gemini

### Expected Behavior (Pi Side)
```
onDisconnect called
Device disconnected
onConnect called
Device connected
[Gemini continues responding]
```

### Success Criteria
- [ ] Disconnect completes without crashing app
- [ ] Reconnection is smooth
- [ ] Gemini continues operating
- [ ] No stuck processes
- [ ] Memory still intact (ask Buddy "What were we talking about?")

---

## Test 7: Memory Persistence (3 minutes)

### Procedure
1. While still connected, speak: "Remember that I like coffee."
2. Disconnect phone
3. Reconnect phone
4. Speak: "What do I like?"
5. Buddy should reference the fact

### Success Criteria
- [ ] Buddy correctly remembers "coffee"
- [ ] Memory survives disconnect/reconnect
- [ ] No memory corruption

---

## Final Verification Summary

### Phase 5 Components
| Component | Test | Status | Notes |
|-----------|------|--------|-------|
| BLE GATT Server | Test 1 | ⏳ | Should start cleanly |
| BLE Discovery | Test 2 | ⏳ | Pocketbot appears in scan |
| BLE Connection | Test 3 | ⏳ | Phone connects to Pi |
| Gemini AI | Test 4 | ⏳ | Responds to voice naturally |
| Internet Tools | Test 4 | ⏳ | Weather tool works |
| Memory System | Test 7 | ⏳ | Persists across reconnects |
| Audio I/O | Test 4 | ⏳ | Microphone & speaker work |

### Overall Phase 5 Status
- [ ] All 7 tests PASS → Phase 5 is healthy, safe to proceed with Phase 6
- [ ] 6/7 tests PASS → Phase 5 mostly working, note failure for reference
- [ ] <6/7 tests PASS → Phase 5 has issues, debug before Phase 6

---

## Troubleshooting Quick Links

**BLE Server Won't Start:**
- [ ] Check BlueZ: `sudo systemctl status bluetooth`
- [ ] Check adapter: `hciconfig hci0`
- [ ] Restart: `sudo systemctl restart bluetooth`

**Pocketbot Not in Scan:**
- [ ] Run diagnostic: `python3 ~/pocketbot/stage5_ble_diagnostics.py`
- [ ] Check GATT server logs for errors
- [ ] Try disconnecting all devices, full restart

**Gemini Not Responding:**
- [ ] Check API key: `echo $GEMINI_API_KEY`
- [ ] Check internet: `ping google.com`
- [ ] Check model availability: `echo $GEMINI_LIVE_MODEL`

**Memory Not Working:**
- [ ] Check data dir: `ls ~/pocketbot/data/`
- [ ] Check permissions: `ls -la ~/pocketbot/data/`
- [ ] Clear and restart: `rm ~/pocketbot/data/*.json && python3 ~/phase5_test.py`

**Audio Issues:**
- [ ] Test mic: `arecord -l`
- [ ] Test speaker: `echo "test" | espeak`
- [ ] Check volume: `alsamixer`

---

## Sign-Off Template

**Date:** ______________  
**Tester:** ______________  
**Pi:** 10.235.252.153  
**S22 Model:** ______________  

**Tests Passed:** _____ / 7

**Notable Findings:**
_______________________________________________________

**Phase 5 Status:** 
- [ ] ✅ HEALTHY - Proceed with Phase 6
- [ ] ⚠️ PARTIAL - Note issues before Phase 6
- [ ] ❌ BROKEN - Debug before Phase 6

**Approval to Proceed with Phase 6:**
- [ ] YES - Phase 5 is stable
- [ ] NO - Phase 5 needs fixing

---

**Use this checklist BEFORE and AFTER each Phase 6 development session.**
