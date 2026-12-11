# Pocketbot + Buddy Companion System Architecture

**Document:** System architecture for Pocketbot (Raspberry Pi) and Buddy Companion (Android)  
**Last Updated:** 11 December 2026  
**Version:** 0.1 DRAFT

---

## High-Level System Overview

```
┌─────────────────────────┐                  ┌──────────────────────────┐
│   Samsung Galaxy S22    │                  │  Raspberry Pi Zero 2 W   │
│   (Buddy Companion)     │                  │     (Pocketbot)          │
│                         │                  │                          │
│  ┌────────────────────┐ │                  │  ┌──────────────────────┐│
│  │   Android App UI   │ │                  │  │  Gemini Live API     ││
│  │  (Jetpack Compose) │ │                  │  │  (Speech-to-Speech)  ││
│  └────────────────────┘ │                  │  └──────────────────────┘│
│           ↕             │                  │           ↕              │
│  ┌────────────────────┐ │                  │  ┌──────────────────────┐│
│  │   BLE Manager      │ │◄─────── BLE ────►│  │   BLE Server         ││
│  │  (Central/Client)  │ │   (Custom GATT)  │  │  (Peripheral)        ││
│  └────────────────────┘ │                  │  └──────────────────────┘│
│           ↕             │                  │           ↕              │
│  ┌────────────────────┐ │                  │  ┌──────────────────────┐│
│  │  Phone Services    │ │                  │  │   Conversation Loop  ││
│  │  - GPS             │ │                  │  │   - Memory           ││
│  │  - Calendar        │ │                  │  │   - Persona          ││
│  │  - Notifications   │ │                  │  │   - Tools            ││
│  │  - YouTube         │ │                  │  │   - Audio            ││
│  │  - Media Player    │ │                  │  │   - OLED Face        ││
│  └────────────────────┘ │                  │  └──────────────────────┘│
└─────────────────────────┘                  └──────────────────────────┘

                             Bluetooth Classic
                              (Audio stream)
                              Audio A5 connection
                                   ↓
                          (Existing, unchanged)
```

---

## Component Details

### Raspberry Pi Zero 2 W (Pocketbot)

#### Hardware
- **CPU:** ARM Cortex-A53 × 4, 1.2 GHz
- **RAM:** 512 MB
- **OS:** Raspberry Pi OS Lite 64-bit (Debian 13)
- **Audio I/O:** 
  - Input: INMP441 I2S microphone
  - Output: MAX98357A I2S amplifier + speaker
- **Display:** SSD1306 OLED 128×64 I2C (0x3C)
- **Button:** GPIO17 (inverted polarity)
- **Wireless:** onboard WiFi, Bluetooth Classic (audio), **BLE (future, software)**

#### Software Stack
- **Runtime:** Python 3.13
- **API:** Google Gemini Live (native audio-to-audio)
- **Core Modules:**
  - `config.py` — Environment variables, settings
  - `pocketbot/memory.py` — JSON-based fact & history storage
  - `pocketbot/persona.py` — Buddy personality & system prompt
  - `pocketbot/volume.py` — Software audio gain control
  - `tools/face.py` — OLED animated face (Luma library)
  - `tools/internet.py` — Web search, news, weather, geocoding
- **BLE (New):** Python `bleak` or `bleach` library (TBD)

#### Responsibility
- ✅ Runs Gemini Live conversation
- ✅ Manages memory (facts, history)
- ✅ Maintains personality & mood
- ✅ Executes tool calls (news search, weather, etc.)
- ✅ Animates face (OLED)
- ✅ Receives user audio (microphone + physical button)
- ✅ Outputs speech (speaker)
- ⏳ Hosts BLE GATT server for phone commands
- ⏳ Sends commands to phone (play video, get location, etc.)
- ✅ Receives phone events (battery low, incoming call, etc.)

---

### Samsung Galaxy S22 (Buddy Companion)

#### Hardware
- **CPU:** Snapdragon 8 Gen 1
- **RAM:** 8 GB
- **OS:** Android 13+
- **Connectivity:** WiFi, Bluetooth Classic (audio), **BLE (central client)**
- **Sensors:** GPS, accelerometer, gyroscope
- **Display:** 6.1" AMOLED, 2340 × 1080
- **Notifications:** Android Notification API
- **Calendar:** Android Calendar Provider
- **Media:** YouTube app, native media player

#### Software Stack
- **Language:** Kotlin
- **UI Framework:** Jetpack Compose (declarative)
- **BLE API:** Android `BluetoothManager`, `BluetoothGatt`
- **Background:** Kotlin Coroutines, WorkManager (for reconnection)
- **Services:** LocationManager, CalendarProvider, MediaController

#### Responsibility
- ✅ Discovers Pocketbot BLE peripheral
- ✅ Connects and bonds (pairing)
- ✅ Subscribes to notifications (commands, events)
- ✅ Receives commands from Pi
- ✅ Executes phone actions (play video, get GPS, etc.)
- ✅ Sends responses back to Pi
- ✅ Monitors phone events (battery, notifications, calls)
- ✅ Sends unsolicited events to Pi
- ✅ Handles disconnection and automatic reconnection
- ✅ Maintains BLE connection state UI

---

## BLE Communication Layer

### GATT Service Architecture

```
Pocketbot (Peripheral / Server)
│
└─ Primary Service: Pocketbot Command Service (0xB000)
   │
   ├─ Characteristic: Command (0xB001) [Notify]
   │  └─ Descriptor: CCCD (enable notifications from Pi)
   │
   ├─ Characteristic: Response (0xB002) [Write]
   │  └─ Phone writes responses to this characteristic
   │
   └─ Characteristic: Event (0xB003) [Notify]
      └─ Descriptor: CCCD (enable notifications from Phone)
```

### Message Flow (Example: Play Video)

```
1. User asks Pocketbot: "Play the Rick Astley video"
                              ↓
2. Pocketbot Gemini processes: "play_video action detected"
                              ↓
3. Pocketbot sends Command via B001 (notify):
   {
     "id": "cmd_001",
     "action": "play_video",
     "payload": {"video_id": "dQw4w9WgXcQ", "title": "Rick Astley..."}
   }
                              ↓
4. Phone BLE Manager receives notification
                              ↓
5. Phone app parses command, calls YouTube API
                              ↓
6. Phone sends Response via B002 (write):
   {
     "id": "cmd_001",
     "status": "success",
     "result": {"playing": true, "duration_ms": 212000}
   }
                              ↓
7. Pocketbot receives response
                              ↓
8. Pocketbot tells Gemini: "Video is now playing"
                              ↓
9. Gemini responds to user: "Playing 'Never Gonna Give You Up'"
```

---

## State Machines

### Phone BLE Connection State

```
START
  ↓
DISCONNECTED ◄─────────────────────────────────────────┐
  ↓ (user taps "Connect")                              │
SCANNING                                               │
  ↓ (Pocketbot found)                                  │
CONNECTING                                             │
  ↓ (connection established)                           │
DISCOVERING ──(service not found)──→ ERROR ────────────┤
  ↓ (service discovered)                               │
CONNECTED ◄──(auto-reconnect)                          │
  │                                                    │
  ├─→ (BLE link lost) ──→ RECONNECTING ───────────────┘
  │                        ↓ (success/fail)
  │
  └─→ (user taps "Disconnect") ─→ DISCONNECTED
```

### Pocketbot Command Processing State

```
IDLE (listening to user)
  ↓ (user speaks or button pressed)
PROCESSING (Gemini analyzes)
  ├─→ No command needed → IDLE
  │
  ├─→ Local command (news, weather) → execute → IDLE
  │
  └─→ Phone command (play video, GPS) 
      ↓
      AWAITING_PHONE
      ├─→ Response received ✓ → continue conversation → IDLE
      ├─→ Timeout (10s) → error → IDLE
      └─→ Connection lost → error → IDLE
```

---

## Data Flow Diagrams

### Outbound: Pi → Phone (Commands)

```
Gemini Live (thinks)
     ↓
Tool Call Detected: "play_video"
     ↓
Pocketbot generates Command JSON
     ↓
Command serialized to UTF-8
     ↓
BLE GATT notify (B001)
     ↓
Phone OS receives BLE notification
     ↓
Android BLE Manager callback
     ↓
Buddy Companion app parses JSON
     ↓
Execute action (call YouTube API, etc.)
     ↓
Compose Response JSON
     ↓
Phone sends Response (B002 write)
     ↓
Pocketbot receives BLE write
     ↓
Parse response JSON
     ↓
Resume Gemini conversation with result
```

### Inbound: Phone → Pi (Events)

```
Phone detects event: battery low
     ↓
Compose Event JSON
     ↓
Phone sends Event (B003 notify)
     ↓
Pocketbot receives BLE notification
     ↓
Parse event JSON
     ↓
(May alert user, log event, adjust behavior)
     ↓
Continue operation
```

---

## Security Architecture

### Authentication & Authorization

```
First Connection:
  ├─→ Phone scans for "Pocketbot" device
  ├─→ User confirms pairing (Bluetooth Classic/BLE pairing dialog)
  ├─→ Optional 6-digit PIN entry
  ├─→ Devices bond and exchange keys
  └─→ Future connections skip pairing (key stored)

Each Message:
  ├─→ Command ID must be unique
  ├─→ Command action must be in supported registry
  ├─→ Command payload must pass schema validation
  ├─→ Phone rejects unknown actions
  ├─→ Pocketbot rejects malformed responses
  └─→ No arbitrary shell commands executed
```

### Encryption

- **BLE link:** Encrypted at Bluetooth layer (LE Security Level 2+)
- **Payload:** No additional encryption (trust BLE layer)
- **API Keys:** Never transmitted via BLE (stored locally on each device)

---

## Deployment & Integration

### Phase Breakdown

| Phase | Focus | Deliverable |
|-------|-------|-------------|
| **0** | Setup & scaffolding | Project structure, documentation |
| **1** | Android foundation | App compiles, installs on S22, shows UI |
| **2** | BLE discovery | Phone finds Pocketbot, service discovery |
| **3** | BLE messaging | Test ping/pong, reliable connection |
| **4** | Pi BLE server | Implement Pi side, formal protocol |
| **5** | Reliability | Reconnection, timeouts, edge cases |
| **6** | Media control | YouTube playback commands |
| **7** | Phone services | GPS, notifications, calendar |
| **8** | Vehicle | OBD-II adapter (future, separate connection) |

### Directory Structure

```
C:\RAS AI V4/
├── [Existing Pi code]
├── buddy-companion/
│   ├── app/
│   │   ├── build.gradle.kts
│   │   └── src/main/
│   │       ├── AndroidManifest.xml
│   │       ├── java/com/pocketbot/companion/
│   │       │   ├── MainActivity.kt
│   │       │   ├── BleManager.kt
│   │       │   ├── data/
│   │       │   ├── ui/
│   │       │   └── utils/
│   │       └── res/
│   ├── build.gradle.kts
│   ├── settings.gradle.kts
│   ├── gradlew, gradlew.bat
│   └── local.properties (not committed)
│
└── documentation/
    ├── BLE_PROTOCOL.md (this file)
    ├── ARCHITECTURE.md (this file)
    └── DEVELOPMENT_ROADMAP.md
```

---

## Key Design Principles

1. **Separation of Concerns:** Pi owns AI, Phone owns UI/services
2. **Reliability First:** Expect failures, handle gracefully
3. **Minimal Payload:** Keep BLE messages under 512 bytes
4. **Standard APIs:** Use Android & Pi ecosystem libraries, not custom
5. **Testing at Each Phase:** Verify before proceeding
6. **Documentation-Driven:** Keep BLE_PROTOCOL.md as source of truth

---

## Error Handling Strategy

| Layer | Failure | Recovery |
|-------|---------|----------|
| **BLE Link** | Disconnection | Auto-reconnect, exponential backoff |
| **BLE Characteristic** | Notify fails | Log, retry on next message |
| **BLE Write** | Write times out | Retry up to 3×, then error to user |
| **Command** | Unsupported action | Phone sends error response |
| **Command** | Malformed JSON | Discard, log, no response |
| **Response** | Timeout (10s) | Pi shows error, user can retry |
| **Event** | Lost in transit | Phone sends again on reconnect |

---

## Testing Strategy

### Unit Tests (Android)
- JSON command/response serialization
- UUID parsing
- Error response generation
- State machine transitions

### Integration Tests (Pi ↔ Phone)
- Discover service on reconnect
- Send 10 commands in sequence
- Handle mid-command disconnection
- Verify response order
- Timeout scenarios

### End-to-End Tests
- Real S22 + Pi
- Full connection lifecycle
- Actual Gemini command execution
- Phone service integration

---

## Future Enhancements

1. **Large Message Support:** Chunked protocol for video metadata
2. **Bidirectional Voice:** BLE audio stream (requires BLE 5.2+)
3. **Encryption:** TLS over BLE for sensitive data
4. **Multiple Phones:** Support multiple BLE clients
5. **OBD-II Integration:** Vehicle diagnostics via separate adapter
6. **Offline Mode:** Cache commands when disconnected, sync on reconnect

---

## References

- [Bluetooth SIG - GATT Service Registry](https://www.bluetooth.com/specifications/gatt-services-database/)
- [Android BluetoothGatt Documentation](https://developer.android.com/reference/android/bluetooth/BluetoothGatt)
- [Jetpack Compose Documentation](https://developer.android.com/jetpack/compose/documentation)
- [Google Gemini Live API](https://ai.google.dev/docs/gemini_api_overview)
- [Python bleak Library](https://github.com/hbldh/bleak)

---

**Next:** See DEVELOPMENT_ROADMAP.md for detailed stage breakdown.
