# Phase 6: Pocketbot Gemini AI with BLE Phone Tools

**Goal:** Run Gemini AI on the Raspberry Pi that can invoke phone tools through the BLE bridge.

## Architecture

```
Pocketbot (Pi)
├─ Gemini AI Agent (phase6_test.py)
│  └─ Tool Declarations:
│     ├─ Phone Tools (via BLE): get_location, get_device_info, etc.
│     └─ Internet Tools: web_search, weather
│
└─ GATT Server (gatt_server_complete.py)
   ├─ B002 (Write): Receives tool requests from Gemini, sends to phone
   ├─ B001 (Notify): Receives tool responses from phone, sends to Gemini
   └─ BLE Phone Tools Bridge (ble_phone.py)
      └─ Routes tool calls ↔ phone via BLE

Buddy Companion (S22 Phone)
└─ Listens on B002 for tool requests
   └─ Executes: get_location, get_device_info, etc.
   └─ Sends results on B001
```

## How It Works

1. **User speaks to Pocketbot**: "What's my current location?"
2. **Gemini processes**: Sees `get_location` tool, invokes it
3. **Tool request flows**:
   - Gemini → BLE Bridge → GATT B002 (write)
   - Phone receives on B002 (future Android update needed)
   - Phone executes: reads GPS, gets location
   - Phone sends result on B001 (notify)
   - GATT Server receives on B001
   - BLE Bridge → Gemini (response)
4. **Gemini responds**: "Your location is [coordinates]"

## Files

| File | Purpose |
|------|---------|
| `phase6_test.py` | Gemini test harness with phone tool integration |
| `tools/ble_phone.py` | BLE phone tools bridge (tool declarations + routing) |
| `pocketbot/gatt_server_complete.py` | GATT server (runs continuously, unchanged) |

## Setup

### On Raspberry Pi

1. **GATT server must be running** (started before phase6):
   ```bash
   python3 ~/pocketbot/gatt_server_complete.py
   ```
   Should show:
   ```
   ✅ BLE Server Started Successfully!
   ✅ GATT Application Registered!
   ✅ Advertisement Registered!
   ```

2. **Run phase6 test** (in separate terminal):
   ```bash
   cd ~/
   python3 phase6_test.py
   ```

   Expected output:
   ```
   [Phase 6] Starting Gemini with BLE Phone Tools
   [Phase 6] Tools available: get_location, get_device_info, get_battery_level, ...
   CONVERSATION START - Phase 6: BLE Phone Tools
   [BLE] Registered 5 phone tools: ['get_location', 'get_device_info', 'get_battery_level', 'get_network_info', 'take_screenshot']
   CONNECTED
   ```

### On Android Phone (Future)

The Buddy Companion app needs to be updated to:
1. Listen for tool requests on B002
2. Parse JSON: `{"type": "tool_request", "id": X, "tool": "get_location", "args": {}}`
3. Execute the tool
4. Send result on B001: `{"type": "tool_response", "id": X, "result": {...}}`

Currently, the app only sends/receives text. Tool request bridging requires Android update.

## Testing

### Phase 6a: Gemini + Internet Tools (Works Today)

The phase6_test.py runs with **internet tools** like `web_search` and `weather`:

```bash
python3 phase6_test.py
```

Say to Pocketbot: "What's the weather in San Francisco?"
- Gemini will invoke `weather` tool
- Tool executes on Pi (via internet)
- Pocketbot responds with weather

### Phase 6b: Gemini + Phone Tools (Requires Android App Update)

Once Buddy Companion is updated to handle tool requests:

Say to Pocketbot: "What's my location?"
- Gemini will invoke `get_location` tool
- BLE bridge sends request to phone via B002
- Phone executes and responds via B001
- Pocketbot responds with location

## Supported Phone Tools

| Tool | Args | Returns |
|------|------|---------|
| `get_location` | (none) | `{latitude, longitude, accuracy, timestamp}` |
| `get_device_info` | (none) | `{model, manufacturer, os_version, android_version}` |
| `get_battery_level` | (none) | `{percentage, status, temperature}` |
| `get_network_info` | (none) | `{wifi_connected, signal_strength, mobile_network}` |
| `take_screenshot` | (none) | `{base64_image, timestamp}` |

## Protocol

BLE tool requests/responses use JSON over BLE characteristics:

**Tool Request (Pi → Phone via B002):**
```json
{
  "type": "tool_request",
  "id": 0,
  "tool": "get_location",
  "args": {}
}
```

**Tool Response (Phone → Pi via B001):**
```json
{
  "type": "tool_response",
  "id": 0,
  "result": {
    "latitude": 37.7749,
    "longitude": -122.4194,
    "accuracy": 5.0,
    "timestamp": "2026-12-11T23:00:07Z"
  }
}
```

## Troubleshooting

### "GATT Server not found"
- Ensure `gatt_server_complete.py` is running
- Check: `ps aux | grep gatt_server_complete`

### "BLE bridge timeout"
- Phone not subscribed to B001 notifications
- Buddy Companion app not updated for tool requests yet

### Gemini API errors
- Check `GEMINI_API_KEY` and `GEMINI_LIVE_MODEL` env vars
- Verify venv: `source ~/pocketbot-venv/bin/activate`

### No audio
- Microphone: `arecord -l`
- Speaker: `aplay -l`
- Adjust ALSA device in phase6_test.py if needed

## Next Steps

1. **Phase 6a Test (Internet Tools):**
   - Run phase6_test.py
   - Test web_search and weather tools
   - Verify Gemini processes tool calls

2. **Phase 6b Update (Android App):**
   - Add B002 listener to Buddy Companion
   - Implement tool request JSON parsing
   - Add tool execution (location, device info, etc.)
   - Send results on B001

3. **End-to-End Test:**
   - Run phase6_test.py on Pi
   - Connect S22 to Pocketbot
   - Ask Gemini questions that use phone tools
   - Verify phone tools are invoked and return results

## Status

- ✅ BLE GATT server (gatt_server_complete.py)
- ✅ Gemini agent with tool declarations
- ✅ BLE phone tools bridge
- ✅ Tool routing infrastructure
- ⏳ Android app update (required for phone tool execution)

