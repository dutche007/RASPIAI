# Buddy Companion BLE Scanning - Troubleshooting Guide

## Quick Reference for Auto-Scan Issues

### Expected Behavior (Post-Stage 3)
1. App launches
2. Requests BLE permissions (if not already granted)
3. **Automatically starts scanning** (no manual button tap needed)
4. Shows "Scanning..." status immediately
5. Discovers "Pocketbot" device within 15 seconds
6. User taps to connect

---

## Symptoms & Solutions

### Symptom: App Shows "Scan" Button but Doesn't Auto-Scan

**Check 1: Permissions Granted?**
```bash
# On phone: Settings → Apps → Buddy Companion → Permissions
# Should show: Bluetooth ON, Location ON (or ACCESS_FINE_LOCATION granted)

# Via adb:
adb shell pm list permissions -g com.pocketbot.companion
```

**Check 2: BLE Permissions in Code**
- File: `app/src/main/java/com/pocketbot/companion/MainActivity.kt` lines 52-72
- Should have:
  ```kotlin
  if (hasRequiredPermissions()) {
      bleManager.startScanning()
  } else {
      requestBlePermissions()
  }
  ```

**Check 3: Verify APK Contains Fix**
```bash
# Check build timestamp
dir app\build\outputs\apk\debug\app-debug.apk

# Should be after: 2026-12-11 16:34:55 (the successful build)
# If earlier, rebuild and redeploy:
gradlew.bat clean assembleDebug
adb install -r app\build\outputs\apk\debug\app-debug.apk
```

---

### Symptom: "Pocketbot" Device Not Appearing

**Check 1: Pocketbot Bluetooth Is Powered On**
```bash
# SSH to Pocketbot Pi
ssh bob@pocketbot

# Check Bluetooth status
hciconfig
# Should show: UP RUNNING (not DOWN)

# If DOWN, enable:
sudo hciconfig hci0 up
```

**Check 2: Pocketbot BLE Server Is Advertising**
```bash
# On Pi, run BLE test:
/home/bob/pocketbot_venv/bin/python3 /home/bob/pocketbot/test_ble_standalone.py

# Should show:
# TEST 2: Bluetooth Adapter Detection
# ✅ Bluetooth adapter is available
# (not: "No powered Bluetooth adapters found")
```

**Check 3: Phone Bluetooth Is Enabled**
```bash
# On phone: Settings → Bluetooth → Toggle ON
# Should see "Pocketbot" in discoverable devices list
```

**Check 4: Monitor BLE Scanning on Phone**
```bash
# View BleManager logs during scan
adb logcat -s "BleManager" -v brief

# Should see:
# BleManager: startScanning() called
# BleManager: Scan callback received
# BleManager: Device found: Pocketbot
```

---

### Symptom: App Crashes on Launch

**Solution 1: Check for Permission Crashes**
```bash
adb logcat -s "AndroidRuntime,BleManager" -v brief
# Look for: SecurityException, PermissionException
```

**Solution 2: Clear App Data & Reinstall**
```bash
adb shell pm clear com.pocketbot.companion
adb install -r app/build/outputs/apk/debug/app-debug.apk
adb shell am start -n com.pocketbot.companion/.MainActivity
```

**Solution 3: Check AndroidManifest.xml**
- File: `app/src/main/AndroidManifest.xml`
- Must have:
  ```xml
  <uses-permission android:name="android.permission.BLUETOOTH" />
  <uses-permission android:name="android.permission.BLUETOOTH_ADMIN" />
  <uses-permission android:name="android.permission.BLUETOOTH_SCAN" />
  <uses-permission android:name="android.permission.BLUETOOTH_CONNECT" />
  <uses-permission android:name="android.permission.ACCESS_FINE_LOCATION" />
  ```

---

## Gradle Build Issues

### Issue: "IOException: volume label syntax is incorrect"

**Solution:** Use forward slashes in `local.properties`
```properties
# CORRECT:
sdk.dir=C:/Users/dutch/AppData/Local/Android/Sdk
ndk.dir=C:/Users/dutch/AppData/Local/Android/Sdk/ndk/28.2.13676358

# WRONG (causes error):
sdk.dir=C:\Users\dutch\AppData\Local\Android\Sdk
```

### Issue: "Unable to delete file R.jar"

**Solution:** Kill Java processes
```bash
# Kill gradle/java
taskkill /F /IM java.exe
taskkill /F /IM gradle.exe

# Then rebuild
gradlew.bat clean assembleDebug --no-daemon
```

### Issue: Kotlin Version Mismatch

**Solution:** Match versions across files
- `build.gradle.kts` (root): Kotlin 1.9.21
- `app/build.gradle.kts`: kotlin-stdlib 1.9.21, Compose Compiler 1.5.7
- `gradle.properties`: No duplicate org.gradle.jvmargs

---

## Verification Commands

### Verify Gradle Fix Applied
```bash
cd C:\RAS AI V4\buddy-companion

# Check local.properties uses forward slashes
findstr "sdk.dir" local.properties
# Should show: sdk.dir=C:/Users/dutch/...

# Check gradle.properties has single JVM args line
findstr "org.gradle.jvmargs" gradle.properties
# Should show ONE line with both -Xmx and -XX:MaxMetaspaceSize
```

### Verify Build Succeeds
```bash
.\gradlew.bat assembleDebug
# Should end with: BUILD SUCCESSFUL in Xs
```

### Verify APK Deployed
```bash
adb shell pm list packages com.pocketbot.companion
# Should show: package:com.pocketbot.companion

adb shell pm dump com.pocketbot.companion | findstr versionCode
# Shows installed version
```

### Verify Auto-Scan Code Present
```bash
# Extract APK and check compiled code
# (Advanced—requires DEX decompiler)
# For quick check, just monitor logs:
adb logcat -s "MainActivity,BleManager" -v brief
# Should show: startBleDiscovery() called
# Then: startScanning() called
```

---

## File Locations

| Component | Location |
|-----------|----------|
| Gradle config | `buddy-companion/build.gradle.kts` |
| App build config | `buddy-companion/app/build.gradle.kts` |
| Gradle properties | `buddy-companion/gradle.properties` |
| SDK paths | `buddy-companion/local.properties` |
| MainActivity | `buddy-companion/app/src/main/java/com/pocketbot/companion/MainActivity.kt` |
| BleManager | `buddy-companion/app/src/main/java/com/pocketbot/companion/ble/BleManager.kt` |
| Built APK | `buddy-companion/app/build/outputs/apk/debug/app-debug.apk` |

---

## Debug Flags

**Enable Verbose Logging:**
```bash
# In BleManager class, ensure:
private val logger = LoggerFactory.getLogger(BleManager::class.java)
logger.debug("Device found: $device")

# Then monitor:
adb logcat -s "BleManager" -v brief
```

**Monitor All App Activity:**
```bash
adb logcat -s "MainActivity,BleManager,BluetoothAdapter" -v brief
```

**Check System Bluetooth:**
```bash
adb logcat -s "BluetoothAdapter" -v brief
```

---

## Pocketbot Pi Checklist

1. **Power:** ✓ Pi is powered on
2. **Bluetooth Hardware:** `hciconfig` shows `UP RUNNING`
3. **Bluetooth Service:** `sudo systemctl status bluetooth` shows active
4. **User Permissions:** `groups | grep bluetooth` shows user in bluetooth group
5. **BLE Advertising:** Test suite shows "✅ Bluetooth adapter available"
6. **Network:** `ping pocketbot.local` or `ping 10.235.252.153` succeeds

---

## Quick Start: Deploy Latest Build

```bash
# 1. Build fresh APK
cd C:\RAS AI V4\buddy-companion
gradlew.bat clean assembleDebug

# 2. Deploy
adb install -r app\build\outputs\apk\debug\app-debug.apk

# 3. Clear data & launch
adb shell pm clear com.pocketbot.companion
adb shell am start -n com.pocketbot.companion/.MainActivity

# 4. Monitor
adb logcat -s "BleManager" -v brief
```

---

## Support Contacts

- **Gradle Issues:** See `STAGE_3_BUILD_FIX_COMPLETION.md`
- **BLE Issues:** Check Pi: `ssh bob@pocketbot`
- **App Issues:** Monitor: `adb logcat -s "MainActivity,BleManager"`
- **Git Status:** `git status`, `git log --oneline -5`

---

**Last Updated:** 2026-12-11  
**Status:** ✅ Deployment Complete
