# Pocketbot BLE Protocol Specification

**Last Updated:** 11 December 2026  
**Status:** DRAFT – Awaiting Pi BLE implementation review

---

## Overview

This document defines the Bluetooth Low Energy (BLE) communication protocol between:
- **Peripheral (Server):** Raspberry Pi Zero 2 W running Pocketbot
- **Central (Client):** Samsung Galaxy S22 running Buddy Companion

---

## Service Architecture

### GATT Service Definition

| Property | Value | Notes |
|----------|-------|-------|
| **Service UUID** | `0000B000-0000-1000-8000-00805F9B34FB` | 16-bit alias: 0xB000 |
| **Service Name** | Pocketbot Command Service | Custom BLE service |
| **Service Type** | Primary | Discoverable, non-generic |

### Characteristics

#### 1. Command Characteristic

| Property | Value |
|----------|-------|
| **UUID** | `0000B001-0000-1000-8000-00805F9B34FB` |
| **Short UUID** | 0xB001 |
| **Direction** | Pi → Phone |
| **Properties** | Notify, Indicate |
| **CCCD** | Required (Client Characteristic Configuration Descriptor) |
| **Max Payload** | 512 bytes (can be extended) |
| **Encoding** | UTF-8 JSON |

**Purpose:** Pocketbot sends commands to phone (e.g., "open YouTube", "get GPS location")

**Example Command:**
```json
{
  "id": "cmd_12345",
  "action": "play_video",
  "payload": {
    "video_id": "dQw4w9WgXcQ",
    "title": "Rick Astley - Never Gonna Give You Up"
  }
}
```

#### 2. Response Characteristic

| Property | Value |
|----------|-------|
| **UUID** | `0000B002-0000-1000-8000-00805F9B34FB` |
| **Short UUID** | 0xB002 |
| **Direction** | Phone → Pi |
| **Properties** | Write, Write Without Response |
| **Max Payload** | 512 bytes |
| **Encoding** | UTF-8 JSON |

**Purpose:** Phone responds to commands from Pi

**Example Response (Success):**
```json
{
  "id": "cmd_12345",
  "status": "success",
  "result": {
    "video_playing": true,
    "duration_ms": 212000
  }
}
```

**Example Response (Error):**
```json
{
  "id": "cmd_12345",
  "status": "error",
  "error_code": "VIDEO_NOT_FOUND",
  "message": "Video ID not found on YouTube"
}
```

#### 3. Event Characteristic

| Property | Value |
|----------|-------|
| **UUID** | `0000B003-0000-1000-8000-00805F9B34FB` |
| **Short UUID** | 0xB003 |
| **Direction** | Phone → Pi |
| **Properties** | Notify, Indicate |
| **CCCD** | Required |
| **Max Payload** | 512 bytes |
| **Encoding** | UTF-8 JSON |

**Purpose:** Phone sends unsolicited events to Pi (e.g., "battery low", "phone locked", "incoming call")

**Example Event:**
```json
{
  "event_type": "battery_status",
  "timestamp": "2026-12-11T13:13:32.000Z",
  "data": {
    "battery_percent": 42,
    "is_charging": false,
    "is_low_battery_mode": true
  }
}
```

---

## Message Format

### Command Message Structure

```json
{
  "id": "<unique_message_id>",          // String, e.g. "cmd_12345" or UUID
  "action": "<command_name>",           // String, e.g. "play_video", "get_gps"
  "payload": {                          // Object, action-specific data
    "param1": "value1",
    "param2": "value2"
  },
  "timeout_ms": 10000                   // Optional, default 10s
}
```

### Response Message Structure

```json
{
  "id": "<matching_command_id>",        // String, matches command ID
  "status": "success|error|timeout",    // String
  "result": {},                         // Object, success data
  "error_code": "ERROR_NAME",           // String, only if status=error
  "message": "Human-readable message",  // String, optional explanation
  "timestamp": "2026-12-11T13:13:32Z"   // ISO 8601 timestamp
}
```

### Event Message Structure

```json
{
  "event_type": "<event_name>",         // String, e.g. "battery_status"
  "timestamp": "2026-12-11T13:13:32Z",  // ISO 8601 timestamp
  "data": {}                            // Object, event-specific data
}
```

---

## Communication Flow

### Request-Response (Synchronous)

```
Pi sends Command (via B001)
     ↓
Phone receives notification
     ↓
Phone processes command
     ↓
Phone sends Response (via B002)
     ↓
Pi receives response
```

**Timeout:** 10 seconds default. Pi retransmits if no response.

### Unsolicited Events (Asynchronous)

```
Phone detects event (battery low, call incoming, etc.)
     ↓
Phone sends Event (via B003)
     ↓
Pi receives notification
     ↓
Pi may respond or just log event
```

---

## Command Registry

### Supported Commands (Phase 1)

| Action | Payload | Response | Status |
|--------|---------|----------|--------|
| `ping` | `{}` | `{"pong": true}` | ✅ Planned |
| `get_status` | `{}` | `{battery%, network, location}` | ⏳ Phase 2 |
| `play_video` | `{video_id, title}` | `{playing, duration_ms}` | ⏳ Phase 6 |
| `get_location` | `{}` | `{lat, lon, accuracy}` | ⏳ Phase 7 |
| `send_notification` | `{title, message}` | `{sent: true}` | ⏳ Phase 7 |

---

## Security & Authentication

### Connection Security

- **Pairing:** BLE bonding required (Bluetooth Classic alternative if pairing unavailable)
- **Encryption:** Default BLE encryption (level 2 or higher)
- **Passkey:** Optional 6-digit PIN for first connection

### Message Validation

- All JSON must be well-formed; malformed messages are rejected
- Command IDs must be unique per connection session
- Responses must match request ID or be discarded
- Maximum message size: 512 bytes (enforced at characteristic level)

### Authorization

- Phone must reject commands not in the supported registry
- Phone must validate command payloads before execution
- Pocketbot must not execute shell commands from phone
- Both devices must handle unknown message types gracefully

---

## Reliability & Reconnection

### Reconnection Behavior

1. Phone connects → subscribes to notifications (B001, B003)
2. Phone sends "ping" to verify service discovery
3. If Pi doesn't respond within 5s, retry up to 3 times
4. If still no response, show "Disconnected" UI and retry periodically

### Message Acknowledgement

- Commands use "notify" (non-blocking)
- Responses use "write" (blocking, waits for ACK from BLE layer)
- Events use "notify" (fire-and-forget, may be lost if BLE dropped)

### Timeout & Retry

| Scenario | Timeout | Retry | Action |
|----------|---------|-------|--------|
| Command sent, no response | 10s | 3x | Show error, retry on user request |
| Event sent, no ACK | 5s | 1x | Log and continue (events are non-critical) |
| Disconnected, reconnect | 30s | ∞ | Show UI, retry every 10s until connected |

---

## Fragmentation & Large Messages

### Current Design

- Payload limited to 512 bytes (MTU ≈ 517 on most devices)
- For Phase 1, assume all commands fit in one message

### Future Enhancement (Phase 6+)

- If video metadata or bulk data needed, use chunked protocol:
  - Fragment ID (UUID)
  - Chunk number (1 of N)
  - Chunk data (up to 500 bytes)
  - CRC16 checksum per chunk

---

## Error Codes

| Code | Meaning | Recovery |
|------|---------|----------|
| `SERVICE_NOT_FOUND` | GATT service not discovered | Reconnect |
| `CHARACTERISTIC_NOT_FOUND` | Characteristic missing | Reconnect, check firmware |
| `NOTIFICATION_NOT_ENABLED` | CCCD not set | Retry subscription |
| `COMMAND_NOT_SUPPORTED` | Action not in registry | Update firmware |
| `PAYLOAD_INVALID` | JSON malformed or missing required field | Check phone app |
| `TIMEOUT` | Command took too long | Retry or escalate to user |
| `INTERNAL_ERROR` | Unexpected error (device crash, OOM, etc.) | Reboot device |

---

## Testing Strategy

### Unit Tests

- [ ] JSON serialization/deserialization
- [ ] Command routing by action name
- [ ] Timeout handling
- [ ] Error response generation

### Integration Tests

- [ ] Pi ↔ Phone connection (Android emulator or S22)
- [ ] Send ping, receive pong
- [ ] Send multiple commands in sequence
- [ ] Handle disconnection and reconnect
- [ ] Verify BLE notification order

### Acceptance Criteria (Stage 3)

1. ✅ Phone discovers Pocketbot GATT service
2. ✅ Phone subscribes to Command characteristic
3. ✅ Phone sends Response via Response characteristic
4. ✅ Pocketbot receives and parses response JSON
5. ✅ Both devices handle disconnection gracefully

---

## Changes Log

| Date | Change | Author | Status |
|------|--------|--------|--------|
| 2026-12-11 | Initial draft based on handover document | Copilot | DRAFT |
| — | To be updated after Pi BLE implementation review | — | PENDING |

---

## Next Steps

1. **Review existing Pi code** for any BLE patterns or UUID conventions
2. **Decide on UUID strategy:**
   - Use proposed UUIDs (0xB000-0xB003)?
   - Or use standard service UUIDs for compatibility?
3. **Implement Pi BLE server** (bleach/bleak library)
4. **Implement Android BLE client** (Android BluetoothGatt API)
5. **Test Stage 3 acceptance criteria**
