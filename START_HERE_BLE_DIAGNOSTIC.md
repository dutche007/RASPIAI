# 🎯 START HERE: BLE Discovery Diagnostic

**Problem**: Buddy Companion can't find Pocketbot BLE device  
**Status**: Root cause unknown → Diagnostic toolkit ready  
**Goal**: Identify issue and apply fix in 30-45 minutes  

---

## 📋 WHAT HAPPENED

Your Buddy Companion app on Samsung S22 isn't discovering the Pocketbot BLE device, even though:
- ✅ Pocketbot server is running on Pi
- ✅ Bluetooth adapter is UP and broadcasting
- ✅ Device appears as discoverable
- ❌ But we don't know WHAT it's advertising

---

## 💡 KEY DISCOVERY

**The app uses a STRICT UUID filter:**

```kotlin
scanFilter = ScanFilter.Builder()
    .setServiceUuid(POCKETBOT_SERVICE_UUID)  // UUID = 0000B000-...
    .build()
```

**This means**:
- Device name alone isn't enough
- The Pi MUST advertise the specific service UUID
- If UUID is missing → app won't see it

**Most likely issue** (60% probability):
- Pi advertising: "Pocketbot" ✅
- Pi advertising: UUID 0000B000...? ❌

---

## 🚀 QUICK START (3 options)

### Option A: I want to start RIGHT NOW ⚡
**Read**: [NEXT_ACTION_QUICK_START.md](C:/RAS%20AI%20V4/NEXT_ACTION_QUICK_START.md)  
**Time**: 5 minutes to understand what to do  
**Then**: Follow the 5-terminal diagnostic procedure

### Option B: I want step-by-step guidance 📖
**Read**: [EXECUTE_NOW_BLE_VERIFY.md](C:/RAS%20AI%20V4/EXECUTE_NOW_BLE_VERIFY.md)  
**Time**: 10 minutes to run the diagnostic  
**Includes**: Expected outputs, checklists, scenario identification

### Option C: I want deep understanding first 🔬
**Read**: [DIAGNOSTIC_BLE_ADVERTISEMENT.md](C:/RAS%20AI%20V4/DIAGNOSTIC_BLE_ADVERTISEMENT.md)  
**Time**: 15-20 minutes to understand all details  
**Then**: [EXECUTE_NOW_BLE_VERIFY.md](C:/RAS%20AI%20V4/EXECUTE_NOW_BLE_VERIFY.md) for execution

---

## 📂 DOCUMENT GUIDE

### 🟢 START THESE FIRST
| File | Purpose | Time | Use When |
|------|---------|------|----------|
| **[NEXT_ACTION_QUICK_START.md](C:/RAS%20AI%20V4/NEXT_ACTION_QUICK_START.md)** | 3-step quick guide | 5 min | You want to start NOW |
| **[EXECUTE_NOW_BLE_VERIFY.md](C:/RAS%20AI%20V4/EXECUTE_NOW_BLE_VERIFY.md)** | 5-terminal procedure | 10 min | You want detailed steps |

### 🟡 REFERENCE DURING TESTING
| File | Purpose | Time | Use When |
|------|---------|------|----------|
| **[DIAGNOSTIC_BLE_ADVERTISEMENT.md](C:/RAS%20AI%20V4/DIAGNOSTIC_BLE_ADVERTISEMENT.md)** | Deep troubleshooting | 15 min | You want full details |
| **[CHECKPOINT_DIAGNOSTIC_READY.md](C:/RAS%20AI%20V4/CHECKPOINT_DIAGNOSTIC_READY.md)** | Status overview | 5 min | You want context |

### 🔵 NAVIGATION & INDEX
| File | Purpose | Time | Use When |
|------|---------|------|----------|
| **[INDEX_STAGE4_TOOLKIT.md](C:/RAS%20AI%20V4/INDEX_STAGE4_TOOLKIT.md)** | Master guide | 10 min | You want to find things |
| **[SESSION_DIAGNOSTIC_SUMMARY.md](C:/RAS%20AI%20V4/SESSION_DIAGNOSTIC_SUMMARY.md)** | Session summary | 10 min | You want background info |

### 📚 SUPPORTING DOCS
| File | Purpose |
|------|---------|
| README_STAGE4_DEBUG.md | Overview |
| TEST_DISCOVERY_NOW.md | Simple app-level test |
| QUICK_DEBUG_CHECKLIST.md | 7-step checklist |
| DIAGNOSTIC_TOOLKIT.md | 50+ copy-paste commands |
| STAGE_4_DEBUG_GUIDE.md | Comprehensive reference |
| STAGE_4_CURRENT_STATUS.md | System health check |

---

## 🛠️ THE DIAGNOSTIC PROCEDURE

### In 5 Parallel Terminals:

**Terminal 1**: Capture raw BLE packets
```bash
ssh bob@10.235.252.153
sudo hcidump -i hci0 -R
```
✅ You should see continuous hex output every 1-2 seconds

**Terminal 2**: Check device name
```bash
ssh bob@10.235.252.153
bluetoothctl
  scan on
  # Wait 5 seconds
  scan off
```
✅ You should see: `[NEW] Device B8:27:EB:04:BD:3E Pocketbot`

**Terminal 3**: Check service UUID
```bash
ssh bob@10.235.252.153
bluetoothctl
  info B8:27:EB:04:BD:3E
```
✅ You should see: `UUID: Vendor specific (0000b000-0000-1000-8000-00805f9b34fb)`

**Terminal 4**: Independent BLE scanner
```
On S22:
1. Install nRF Connect from Play Store
2. Open app
3. Tap Scan
4. Look for "Pocketbot"
```
✅ You should see: Device with UUID visible

**Terminal 5**: Verify app filter
```
Windows: Open BleManager.kt
Search: setServiceUuid
Verify: UUID = 0000B000-0000-1000-8000-00805F9B34FB
```
✅ Should match (it should)

---

## 📊 WHAT YOUR RESULTS MEAN

### ✅ ALL TESTS PASS
Advertisement is perfect → Problem is **in app logic**
- Next: Debug `onScanResult()` callback in app

### ❌ hcidump: No packets
Server not running → Run:
```bash
/home/bob/start_ble_server.sh
```

### ❌ No device name
Add name:
```bash
sudo hciconfig hci0 name Pocketbot
/home/bob/start_ble_server.sh
```

### ❌ No service UUID
Enable UUID in advertisement (most likely issue):
- Edit [gatt_server_simple.py](C:/RAS%20AI%20V4/pocketbot/gatt_server_simple.py)
- Or use [ble_server.sh](C:/RAS%20AI%20V4/pocketbot/ble_server.sh) (has UUID built-in)

---

## 🎯 SUCCESS CRITERIA

You'll know when you're done when:

✅ You can answer "What's in the advertisement?"  
✅ You can answer "Why isn't the app finding it?"  
✅ You have a specific fix ready to apply  
✅ You've tested with nRF Connect  

---

## ⏱️ TIMELINE

| Step | Time | Status |
|------|------|--------|
| Read quick start guide | 5 min | ⏳ Now |
| Set up 5 terminals | 5 min | ⏳ Next |
| Run diagnostics | 10 min | ⏳ Then |
| Identify issue | 2 min | ⏳ Then |
| Apply fix | 5-15 min | ⏳ Finally |
| **TOTAL** | **27-37 min** | ⏳ |

---

## 📌 KEY FILES TO REFERENCE

**During Diagnostic**:
- [EXECUTE_NOW_BLE_VERIFY.md](C:/RAS%20AI%20V4/EXECUTE_NOW_BLE_VERIFY.md) - Main guide
- [DIAGNOSTIC_BLE_ADVERTISEMENT.md](C:/RAS%20AI%20V4/DIAGNOSTIC_BLE_ADVERTISEMENT.md) - Details

**Code to Review**:
- [BleManager.kt](C:/RAS%20AI%20V4/buddy-companion/app/src/main/java/com/pocketbot/companion/ble/BleManager.kt) - App scan filter
- [gatt_server_simple.py](C:/RAS%20AI%20V4/pocketbot/gatt_server_simple.py) - Pi server
- [ble_server.sh](C:/RAS%20AI%20V4/pocketbot/ble_server.sh) - Alternative startup

**Status**:
- [CHECKPOINT_DIAGNOSTIC_READY.md](C:/RAS%20AI%20V4/CHECKPOINT_DIAGNOSTIC_READY.md) - Current status

---

## 🚦 WHAT HAPPENS NEXT

1. You run the 5-terminal diagnostic (10 min)
2. You fill in the checklist (2 min)
3. You tell me your results
4. I identify the exact scenario (1 min)
5. I provide the specific fix (1 min)
6. You apply the fix (5-15 min)
7. You retest with nRF Connect (5 min)
8. We verify it works ✅

---

## 🎓 WHAT YOU'LL LEARN

After this diagnostic, you'll understand:
- ✅ How BLE advertisement works
- ✅ What happens during device discovery
- ✅ Why the app uses a strict UUID filter
- ✅ How to debug BLE issues independently
- ✅ Exactly what's wrong with your setup

---

## ❓ QUICK QUESTIONS

**Q: Do I need to install anything?**
A: Yes, nRF Connect on S22 (free from Play Store). That's it.

**Q: What if I don't have 5 terminals?**
A: You can do this with 2-3 terminals. Slower but same result.

**Q: How long does this actually take?**
A: 10 minutes of actual testing + 5-15 minutes to fix.

**Q: What if the diagnostic doesn't show the problem?**
A: Then it's definitely in the app logic, and we debug the callback.

**Q: Can I undo changes if something goes wrong?**
A: Yes, the fixes are reversible (just restart server or revert file).

---

## 🎬 READY TO START?

### Pick your path:

🚀 **I'm ready to start NOW**  
→ Open [NEXT_ACTION_QUICK_START.md](C:/RAS%20AI%20V4/NEXT_ACTION_QUICK_START.md)

📖 **I want step-by-step instructions**  
→ Open [EXECUTE_NOW_BLE_VERIFY.md](C:/RAS%20AI%20V4/EXECUTE_NOW_BLE_VERIFY.md)

🔬 **I want to understand everything first**  
→ Open [DIAGNOSTIC_BLE_ADVERTISEMENT.md](C:/RAS%20AI%20V4/DIAGNOSTIC_BLE_ADVERTISEMENT.md)

---

## ⚠️ IMPORTANT: Check hcidump First

**Before starting the diagnostic**, verify hcidump is installed:

```bash
ssh bob@10.235.252.153
which hcidump
```

**If you get "not found"**:
→ Follow [QUICK_FIX_HCIDUMP_MISSING.md](C:/RAS%20AI%20V4/QUICK_FIX_HCIDUMP_MISSING.md)
- Takes 2 minutes to install
- Then continue with diagnostic

**If hcidump is found**:
→ You're ready! Continue with diagnostic.

---

## 💬 NEXT STEP

**Choose your path above** or **fix hcidump** if needed, then start the procedure.

You'll have your answer in 10 minutes. 🎯

---

*Status: Ready to execute. All tools prepared. Awaiting your results.*
