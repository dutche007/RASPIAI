# Pocketbot + Buddy Companion Development Roadmap

**Document:** Detailed development stages and acceptance criteria  
**Last Updated:** 11 December 2026  
**Version:** 0.1 DRAFT

---

## Overview

This roadmap details Stages 0–8 with specific acceptance criteria, deliverables, and estimated effort for each stage.

---

## Stage 0: Workspace Preparation ✅ IN PROGRESS

**Objective:** Set up the development environment and project structure without modifying working Pi code.

**Duration:** 1–2 hours  
**Developers:** Copilot  
**Primary Environment:** Windows VS Code + Git

### Tasks

- [x] Inspect existing Pocketbot repository (Git status, file structure)
- [x] Check Java, Kotlin, Gradle, Android SDK availability
- [x] Search Pi code for existing BLE implementations
- [x] Create `buddy-companion/` directory for Android project
- [x] Create `documentation/` directory for shared specs
- [x] Create BLE_PROTOCOL.md (communication spec)
- [x] Create ARCHITECTURE.md (system design)
- [x] Create DEVELOPMENT_ROADMAP.md (this file)
- [ ] Update .gitignore with Android entries
- [ ] Create VS Code workspace file
- [ ] Verify Git history intact, no files moved or deleted
- [ ] Set `ANDROID_HOME` environment variable
- [ ] Confirm ADB can detect Samsung S22

### Acceptance Criteria

- ✅ No existing Pi code modified or deleted
- ✅ Documentation created and reviewed
- ✅ Directory structure matches proposal
- ✅ Git history remains clean
- ✅ All documentation committed to `main` branch

### Deliverables

- `documentation/BLE_PROTOCOL.md` — GATT service spec
- `documentation/ARCHITECTURE.md` — System architecture
- `documentation/DEVELOPMENT_ROADMAP.md` — This file
- Updated `.gitignore`
- `.vscode/settings.json` (optional)

### Sign-Off

- [ ] Project manager approves structure
- [ ] Copilot confirms no Pi code modified

---

## Stage 1: Android Application Foundation

**Objective:** Create a bare-minimum Android app that installs on Samsung S22 and displays Buddy Companion UI.

**Duration:** 2–4 hours  
**Developers:** Copilot  
**Primary Environment:** Windows VS Code + Android SDK + Gradle

### Prerequisites

- Stage 0 complete
- Android SDK installed and working
- ADB can communicate with S22
- Gradle wrapper downloaded and cached

### Tasks

- [ ] Create Kotlin Android project using official template
- [ ] Configure Gradle (build.gradle.kts for app and project)
- [ ] Add Jetpack Compose and Kotlin Coroutines dependencies
- [ ] Create MainActivity.kt with basic Compose UI
- [ ] Design initial Buddy Companion interface:
  - App title: "Buddy Companion"
  - Bluetooth status indicator
  - "Scan" button
  - "Connect/Disconnect" controls
  - "Discovered Devices" list
  - "Diagnostic Log" panel
- [ ] Add AndroidManifest.xml with required permissions:
  - `BLUETOOTH`, `BLUETOOTH_ADMIN`, `BLUETOOTH_CONNECT`, `BLUETOOTH_SCAN`
  - `ACCESS_FINE_LOCATION`, `ACCESS_COARSE_LOCATION` (for scanning)
  - `INTERNET` (for future cloud features)
- [ ] Create dark theme colors
- [ ] Generate signed/unsigned APK
- [ ] Install APK on Samsung S22 via ADB
- [ ] Verify app launches and displays UI
- [ ] Test UI responsiveness (buttons, text, etc.)

### Acceptance Criteria

1. ✅ APK builds successfully via Gradle
2. ✅ APK installs on Samsung S22 without errors
3. ✅ App launches and displays Buddy Companion UI
4. ✅ Buttons are clickable (even if non-functional yet)
5. ✅ App does not crash on startup
6. ✅ Dark theme applied throughout
7. ✅ All required permissions requested and displayed
8. ✅ Diagnostic log updates as app runs (e.g., "App started", "Scan requested")

### Deliverables

- `buddy-companion/app/build.gradle.kts` — App configuration
- `buddy-companion/build.gradle.kts` — Project configuration
- `buddy-companion/settings.gradle.kts` — Gradle settings
- `buddy-companion/app/src/main/AndroidManifest.xml` — Manifest
- `buddy-companion/app/src/main/java/com/pocketbot/companion/MainActivity.kt` — Main activity
- `buddy-companion/app/src/main/res/` — UI resources (layouts, strings, colors)
- Unsigned APK: `buddy-companion/app/build/outputs/apk/debug/app-debug.apk`

### Sign-Off

- [ ] Copilot confirms APK installs and launches
- [ ] Developer verifies UI on physical S22
- [ ] Proceed to Stage 2 only after verification

---

## Stage 2: BLE Scanning & Discovery

**Objective:** Implement BLE scanning on the phone. Discover Pocketbot peripheral without connecting yet.

**Duration:** 2–3 hours  
**Developers:** Copilot, Android  
**Primary Environment:** Windows VS Code + Android SDK

### Prerequisites

- Stage 1 complete
- Pocketbot running on Pi (or emulated for testing)
- Phone can see Pi's Bluetooth name

### Tasks

- [ ] Add BleManager.kt to handle Bluetooth operations
- [ ] Implement BLE scanning:
  - Create `BluetoothManager` from context
  - Create `BluetoothLeScanner`
  - Define scan callback to filter for "Pocketbot" device
  - Start/stop scan based on user button tap
- [ ] Update MainActivity to show scan results:
  - Device name, RSSI (signal strength), MAC address
  - Highlight "Pocketbot" device if found
- [ ] Implement device list UI (RecyclerView or Compose lazy list)
- [ ] Add permission handling for Bluetooth and location (Android 12+)
- [ ] Display scan status (scanning, found, error)
- [ ] Update diagnostic log with scan events

### Acceptance Criteria

1. ✅ Scan starts when user taps "Scan" button
2. ✅ Discovered devices appear in list with name and RSSI
3. ✅ "Pocketbot" device is identified and highlighted
4. ✅ Scan stops when user taps "Stop" or timeout (30s)
5. ✅ App handles Bluetooth disabled error gracefully
6. ✅ App handles missing permissions (shows rationale dialog)
7. ✅ Diagnostic log updates: "Scan started", "Found Pocketbot", "Scan stopped"

### Deliverables

- `buddy-companion/app/src/main/java/com/pocketbot/companion/BleManager.kt` — BLE operations
- `buddy-companion/app/src/main/java/com/pocketbot/companion/ui/` — UI components
- Updated `MainActivity.kt` with scan button integration
- Updated `AndroidManifest.xml` with Bluetooth permissions

### Sign-Off

- [ ] Copilot verifies scan finds Pocketbot on Pi
- [ ] Developer tests permission dialogs on S22
- [ ] Diagnostic log entries confirmed

---

## Stage 3: BLE Connection & Service Discovery

**Objective:** Connect to Pocketbot and discover the GATT service. Display connected state.

**Duration:** 2–3 hours  
**Developers:** Copilot, Android  
**Primary Environment:** Windows VS Code + Android SDK

### Prerequisites

- Stage 2 complete
- Pocketbot BLE peripheral running (Pi side, may be stub)
- BLE_PROTOCOL.md finalized

### Tasks

- [ ] Implement `BluetoothGatt` connection:
  - Create `BluetoothGattCallback` subclass
  - Implement `onConnectionStateChange()`, `onServicesDiscovered()`
  - Handle errors and disconnections
- [ ] Add connection UI:
  - "Connecting..." state indicator
  - "Connected" state with Pocketbot name
  - "Disconnected" button
  - Automatic disconnect on app close
- [ ] Implement service discovery:
  - Query GATT services after connection
  - Look for Pocketbot service (UUID 0xB000)
  - Retrieve Command, Response, Event characteristics
  - Verify CCCD descriptors for notifications
- [ ] Subscribe to notifications:
  - Enable notifications on Command characteristic (B001)
  - Enable notifications on Event characteristic (B003)
  - Implement `onCharacteristicChanged()` callback
- [ ] Update diagnostic log with connection events

### Acceptance Criteria

1. ✅ User taps "Connect" → "Connecting..." shown
2. ✅ After ~3 seconds: "Connected to Pocketbot" displayed
3. ✅ Service UUID 0xB000 discovered successfully
4. ✅ Characteristics B001, B002, B003 found
5. ✅ CCCD descriptors written successfully
6. ✅ User taps "Disconnect" → clean disconnect
7. ✅ Connection lost (manual or Pi restart) → "Disconnected" shown
8. ✅ Diagnostic log: "Connected", "Service discovered", "Subscribed to notifications"
9. ✅ No crashes or unhandled exceptions

### Deliverables

- Updated `BleManager.kt` with connection and discovery logic
- Updated `MainActivity.kt` with connection state UI
- Updated diagnostic log display

### Sign-Off

- [ ] Copilot verifies connection to real Pi or stub server
- [ ] Developer tests connection/disconnection cycle 5× without crashes
- [ ] Service discovery confirmed in diagnostic log

---

## Stage 4: Pi BLE Server Implementation

**Objective:** Implement BLE GATT server on Pocketbot. Establish reliable two-way communication.

**Duration:** 3–4 hours  
**Developers:** Copilot, Python  
**Primary Environment:** Raspberry Pi + SSH/VS Code Remote

### Prerequisites

- Stage 3 complete
- Pi running and SSH accessible
- BLE_PROTOCOL.md finalized and approved

### Tasks

- [ ] Choose Python BLE library (bleak, bleach, or native)
- [ ] Implement GATT server:
  - Create service 0xB000
  - Add characteristics B001 (Command, notify), B002 (Response, write), B003 (Event, notify)
  - Implement write callbacks for B002 (responses)
- [ ] Implement command listener:
  - Parse incoming JSON on B001 notify
  - Route to Gemini or local handler
  - Generate response
  - Send via B002
- [ ] Implement event sender:
  - Capture phone events (battery, etc.)
  - Send via B003 notifications
- [ ] Add BLE startup/shutdown to main.py
- [ ] Handle disconnections and reconnections gracefully
- [ ] Add logging for all BLE events

### Acceptance Criteria

1. ✅ BLE server starts without errors
2. ✅ Phone can discover and connect
3. ✅ Both devices stay connected for 5+ minutes without timeout
4. ✅ Characteristics are readable/writable from phone
5. ✅ CCCD subscriptions work (phone receives notifications)

### Deliverables

- `pocketbot/ble.py` — BLE server implementation
- Updated `main.py` to initialize BLE server
- Updated `requirements.txt` with BLE library
- BLE server logs in `logs/ble.log`

### Sign-Off

- [ ] Copilot verifies Pi server responds to phone
- [ ] Developer confirms no crash on Pi restart
- [ ] Proceed to Stage 5

---

## Stage 5: BLE Reliability & Error Handling

**Objective:** Test reconnection, timeouts, and edge cases. Ensure robust two-way communication.

**Duration:** 2–3 hours  
**Developers:** Copilot, Android  
**Primary Environment:** Windows VS Code + Raspberry Pi

### Prerequisites

- Stage 4 complete
- Both devices running and paired

### Tasks

- [ ] Test reconnection scenarios:
  - Reboot Pi, verify phone auto-reconnects
  - Restart Bluetooth on S22, verify reconnection
  - Toggle BLE off/on 10×, verify no crashes
- [ ] Test message reliability:
  - Send 100 messages in sequence
  - Verify none are lost or duplicated
  - Measure latency (target: <500ms)
- [ ] Test timeout handling:
  - Pi sends command, phone doesn't respond
  - Verify Pi timeout (10s) and retry logic
- [ ] Test connection loss during message:
  - Disconnect BLE mid-command
  - Verify both devices handle gracefully
  - Verify no UI crashes
- [ ] Test MTU and fragmentation:
  - Send messages at payload limit (512 bytes)
  - Verify handling of oversized payloads

### Acceptance Criteria

1. ✅ Phone reconnects within 5 seconds of Pi restart
2. ✅ No messages lost in 100-message stress test
3. ✅ Latency consistently <500ms
4. ✅ Timeout triggers after 10s, retry succeeds
5. ✅ Mid-connection loss doesn't crash either device
6. ✅ No memory leaks after 1-hour continuous operation

### Deliverables

- Test results document: `documentation/STAGE_5_TEST_RESULTS.md`
- Updated `BleManager.kt` with retry logic and timeout handling
- Updated `pocketbot/ble.py` with timeout and reconnection logic

### Sign-Off

- [ ] Copilot runs all tests and documents results
- [ ] Developer verifies on physical devices
- [ ] Stress test passes without issues

---

## Stage 6: Media Control (YouTube Playback)

**Objective:** Implement YouTube search and video playback commands from Pi.

**Duration:** 3–4 hours  
**Developers:** Copilot, Android  
**Primary Environment:** Windows VS Code + Android SDK

### Prerequisites

- Stage 5 complete
- Reliable BLE messaging working
- YouTube app installed on S22

### Tasks

- [ ] Add phone service commands to registry (see BLE_PROTOCOL.md):
  - `play_video`: Take video ID/title, open in YouTube
  - `pause_video`, `resume_video`, `next_video`, `prev_video`
  - `get_playback_status`: Return current playback state
- [ ] Implement YouTube integration:
  - Use Android Intent to launch YouTube app with video ID
  - Query media player for playback status
  - Send status back to Pi via Response characteristic
- [ ] Update BleManager to handle these commands
- [ ] Add UI for showing current playback status
- [ ] Test with real Gemini queries: "Play the Rick Astley video"

### Acceptance Criteria

1. ✅ Gemini on Pi sends `play_video` command to phone
2. ✅ Phone receives and parses command JSON
3. ✅ YouTube app opens with correct video
4. ✅ Phone sends Response: `{"status": "success", "playing": true}`
5. ✅ Pi receives response and continues conversation
6. ✅ User hears Pocketbot say: "Now playing..."
7. ✅ Commands work 100% of time (5 test runs)

### Deliverables

- Updated `BleManager.kt` with YouTube command handlers
- Updated `MainActivity.kt` with playback status UI
- Test script: `documentation/STAGE_6_TEST_CASES.md`

### Sign-Off

- [ ] Copilot demonstrates full YouTube workflow with Gemini
- [ ] Developer tests voice commands on Pi + S22
- [ ] Video playback confirmed

---

## Stage 7: Phone Services (GPS, Calendar, Notifications)

**Objective:** Add GPS location, calendar events, and notification management.

**Duration:** 4–5 hours  
**Developers:** Copilot, Android  
**Primary Environment:** Windows VS Code + Android SDK

### Prerequisites

- Stage 6 complete
- Commands working reliably
- Permissions framework in place

### Tasks

- [ ] Add GPS commands:
  - `get_location`: Return lat/lon, accuracy, timestamp
  - `start_location_tracking`: Enable background GPS
  - `stop_location_tracking`: Disable background GPS
- [ ] Add calendar commands:
  - `get_calendar_events`: Return events for today/tomorrow
  - `create_calendar_event`: Create new event
  - `cancel_event`: Delete event
- [ ] Add notification commands:
  - `send_notification`: Create Android notification
  - `get_notifications`: List recent notifications
  - `dismiss_notification`: Clear notification
- [ ] Add phone status events:
  - Battery level & charging status
  - Network connectivity (WiFi, cellular)
  - Phone locked/unlocked status
  - Incoming call detection
- [ ] Implement background services for event monitoring
- [ ] Handle permissions for calendar and location

### Acceptance Criteria

1. ✅ Gemini asks: "Where am I?" → Phone returns GPS coordinates
2. ✅ Gemini sends: "Create reminder for 3 PM" → Event appears in calendar
3. ✅ Gemini sends: "Send me a notification" → Notification appears on phone
4. ✅ Phone battery changes → Event sent to Pi within 10 seconds
5. ✅ All commands respond in <2 seconds
6. ✅ No location leaks without user consent

### Deliverables

- Updated `BleManager.kt` with all phone service commands
- New `LocationService.kt`, `CalendarService.kt`, `NotificationService.kt`
- Updated `AndroidManifest.xml` with new permissions
- Updated `MainActivity.kt` to show location, calendar, notifications
- Test script: `documentation/STAGE_7_TEST_CASES.md`

### Sign-Off

- [ ] Copilot demonstrates all services working
- [ ] Developer verifies permissions and privacy handling
- [ ] Integration testing with Gemini completed

---

## Stage 8: Vehicle Integration (OBD-II Adapter)

**Objective:** Plan and implement optional OBD-II adapter support for vehicle diagnostics.

**Duration:** 2–3 hours planning + 4–6 hours implementation  
**Developers:** Copilot, Android  
**Primary Environment:** Windows VS Code + OBD-II simulator/real vehicle

### Prerequisites

- Stage 7 complete
- OBD-II Bluetooth adapter available (optional for MVP)
- Vehicle diagnostics API documentation

### Tasks

- [ ] Design OBD-II communication:
  - Separate BLE connection from OBD adapter (not via Pocketbot)
  - Query VIN, engine health, fuel level, tire pressure, etc.
  - Cache vehicle data in phone app
- [ ] Implement OBD-II client:
  - Connect to Bluetooth OBD adapter
  - Parse OBD-II PIDs (parameter IDs)
  - Implement error handling for incompatible adapters
- [ ] Add vehicle command handlers:
  - `get_vehicle_status`: Engine health, fuel, range
  - `get_diagnostic_codes`: OBD-II trouble codes
  - `clear_diagnostic_codes`: Reset check-engine light
- [ ] Integrate with Gemini:
  - Pocketbot asks: "How's the car?" → Phone queries OBD → Reports status
- [ ] Add vehicle status to phone UI

### Acceptance Criteria

1. ✅ OBD adapter discovered via Bluetooth
2. ✅ VIN and engine status queried successfully
3. ✅ Pocketbot Gemini can ask and receive vehicle data
4. ✅ Works with common OBD-II adapters (Bluetooth + WiFi variants)
5. ✅ Graceful error if no adapter connected

### Deliverables

- New `ObdClient.kt` for OBD-II communication
- Updated `BleManager.kt` with vehicle commands
- Updated `MainActivity.kt` with vehicle status display
- Test documentation: `documentation/STAGE_8_TEST_CASES.md`

### Sign-Off

- [ ] Copilot demonstrates OBD connection and data retrieval
- [ ] Developer tests with real OBD adapter or simulator
- [ ] Vehicle integration verified

---

## Timeline & Effort Summary

| Stage | Title | Duration | Effort | Status |
|-------|-------|----------|--------|--------|
| **0** | Workspace Preparation | 1–2h | 1–2h | 🔄 In Progress |
| **1** | Android Foundation | 2–4h | 2–4h | ⏳ Queued |
| **2** | BLE Scanning | 2–3h | 2–3h | ⏳ Queued |
| **3** | BLE Connection | 2–3h | 2–3h | ⏳ Queued |
| **4** | Pi BLE Server | 3–4h | 3–4h | ⏳ Queued |
| **5** | Reliability | 2–3h | 2–3h | ⏳ Queued |
| **6** | Media Control | 3–4h | 3–4h | ⏳ Queued |
| **7** | Phone Services | 4–5h | 4–5h | ⏳ Queued |
| **8** | Vehicle Integration | 2–3h + 4–6h | 6–9h | ⏳ Queued |
| **TOTAL** | — | 21–31h | 21–31h | — |

**Estimated Project Duration:** 3–4 weeks (depending on iteration and testing)

---

## Rollback & Contingency

### If Stage Fails

- **Stage 1 fails:** Android SDK or Gradle issue → reinstall SDK, verify Java version
- **Stage 2 fails:** BLE scanning not finding device → verify Pi Bluetooth is on, check firmware
- **Stage 3 fails:** Service not discovered → verify UUIDs in BLE_PROTOCOL.md, restart both devices
- **Stage 4 fails:** Pi BLE server crashes → review Pi logs, check Python library compatibility
- **Stage 5 fails:** Reconnection hangs → increase timeout, verify BLE link quality, check for interference
- **Stage 6+ fail:** Phone app commands not working → verify command JSON format, check permission logs

### Recovery Strategy

1. Revert last commit to working state
2. Check detailed logs (Pi: `logs/ble.log`, Phone: logcat via ADB)
3. Identify root cause (config, library version, permissions)
4. Update BLE_PROTOCOL.md or code as needed
5. Re-test current stage before proceeding

---

## Success Criteria

### MVP (Stages 1–5)
- ✅ Buddy Companion app builds and installs on S22
- ✅ Discovers and connects to Pocketbot
- ✅ Reliable two-way communication established
- ✅ No crashes under normal use

### Full Feature Set (Stages 1–8)
- ✅ All above, plus:
- ✅ YouTube playback working
- ✅ GPS location accessible to Pocketbot
- ✅ Calendar integration complete
- ✅ Phone notifications supported
- ✅ OBD-II adapter supported (optional)

---

**Next Steps:** Complete Stage 0 sign-off, then proceed to Stage 1 implementation.
