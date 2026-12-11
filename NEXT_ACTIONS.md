# POCKETBOT V4 — NEXT ACTIONS & ACCEPTANCE CRITERIA

---

## 1. VERIFY GEMINI LIVE MODEL & FREE-TIER ACCESS (PHASE 1)

**Objective:** Confirm current Gemini Live model ID and free-tier availability before building the full application.

**Prerequisites:**
- Gemini API key obtained from Google AI Studio
- `.env` file created with `GEMINI_API_KEY` populated

**Action:**
```bash
cd c:\RAS AI V4
python phase1_test.py
```

**Expected Output:**
```
TESTING gemini-3.8-live api_version= v1beta
CONNECTED gemini-3.8-live v1beta
MSG: ...
DONE gemini-3.8-live v1beta
...
```

**Success Criteria:**
- [ ] At least one model/version combination connects successfully
- [ ] "Say hello in one short sentence" receives a response
- [ ] No authentication errors or quota exhaustion messages
- [ ] Response time < 10 seconds

**If Phase 1 Fails:**
- Check `GEMINI_API_KEY` in `.env` is correct
- Verify model ID in `.env` matches Google's current offerings
- Check official docs: https://ai.google.dev/gemini-api/docs/live
- Try alternate model ID: `gemini-4-live` or `gemini-3.5-flash`

**Outcome:**
- Document which model/version works for your account
- Note any API version preference (v1beta vs v1alpha)
- Confirm free-tier quotas are not exhausted

---

## 2. VERIFY RASPBERRY PI HARDWARE CONFIGURATION (PRE-PHASE 2)

**Objective:** Document actual Pi configuration before testing audio.

**SSH into Pi:**
```bash
ssh bob@<pi-ip-address>
```

**Check Audio Devices:**
```bash
# List ALSA devices
arecord -l

# Expected output (or similar):
# **** List of CAPTURE Hardware Devices ****
# card 0: AudioInjectorPi [AudioInjectorPi], device 0: bcm2835-i2s-simple-card-0 [bcm2835-i2s-simple-card-0]
#   Subdevices: 1/1
#   Subdevice #0: subdevice #0
```

**Check I2C Devices:**
```bash
# List I2C devices
i2cdetect -y 1

# Expected: SSD1306 OLED at address 3C (60 decimal)
# Example output:
#      0  1  2  3  4  5  6  7  8  9  a  b  c  d  e  f
# 00:          -- -- -- -- -- -- -- -- -- -- -- -- --
# 10: -- -- -- -- -- -- -- -- -- -- -- -- -- -- -- --
# 20: -- -- -- -- -- -- -- -- -- -- -- -- -- -- -- --
# 30: -- -- -- -- -- -- -- -- -- -- -- -- 3c -- -- --
```

**Check GPIO Button:**
```bash
# (Python script on Pi)
from gpiozero import Button
button = Button(17, pull_up=True)
print("Pressed:", button.is_pressed)
print("Released:", not button.is_pressed)
# Press button, observe state changes
```

**Check Boot Configuration:**
```bash
# Verify I2S and I2C overlays
grep -E "dtoverlay|dtparam" /boot/firmware/config.txt | grep -E "i2s|i2c|googlevoicehat"

# Expected lines:
# dtparam=i2c_arm=on
# dtparam=i2s=on
# dtoverlay=googlevoicehat-soundcard
```

**Acceptance Criteria:**
- [ ] Audio input device found (arecord -l shows microphone)
- [ ] Audio output device found (paplay or aplay available)
- [ ] I2C device 0x3C (OLED) detected
- [ ] GPIO17 button responds to press/release
- [ ] I2S and I2C overlays are loaded
- [ ] Python venv has `include-system-site-packages = true`

**Document Results:**
```
Pi Configuration Summary:
- Audio input device: __________________
- Audio output device: __________________
- OLED I2C address: 0x3C (or: __________)
- GPIO17 button: Working / Needs testing
- I2S overlay: Active / Missing
- I2C overlay: Active / Missing
- Python: 3.13 / __________ (python3 --version)
- venv include-system-site-packages: __________
```

---

## 3. TEST MICROPHONE → GEMINI → SPEAKER ON PI (PHASE 2)

**Objective:** End-to-end audio flow from hardware to Gemini and back.

**Prerequisites:**
- Phase 1 passed (Gemini connection confirmed)
- Hardware verification complete (Step 2 above)
- SSH access to Pi
- Microphone, speaker, and I2S audio configured

**Action on Pi:**
```bash
cd /path/to/pocketbot-v4
source venv/bin/activate
python phase2_test.py
```

**Expected Behavior:**
1. Display connects to OLED: "PHASE 2 TEST"
2. Prompt: "Press Enter to start recording, then speak..."
3. Record audio for ~5 seconds
4. Send to Gemini Live
5. Receive audio response (~24 kHz)
6. Play audio via speaker
7. Display success message

**Success Criteria:**
- [ ] Microphone captures audio (no silent/empty chunks)
- [ ] Gemini API receives and processes audio
- [ ] Response audio received (not truncated, not empty)
- [ ] Speaker plays response without distortion
- [ ] No RMS (audio level) errors or clipping warnings
- [ ] Test completes in < 20 seconds (network + processing)

**If Phase 2 Fails:**
- **No audio input:** Check microphone connection, arecord device, I2S overlay
- **No audio output:** Check speaker connection, amixer/pactl settings, output device
- **Gemini times out:** Check network, API key, quota
- **Audio distortion/clipping:** Reduce gain factor (currently 0.6) or check RMS values

**Outcome:**
- Document actual audio performance (latency, quality, volume levels)
- Note any gain/volume adjustments needed for your hardware
- Confirm audio sample rates match expectations (16 kHz in, 24 kHz out)

---

## 4. TEST CONTINUOUS FOLLOW-UP TIMEOUT (PHASE 3)

**Objective:** Verify multi-turn conversation with 10-second inactivity timeout.

**Prerequisites:**
- Phase 2 passed (audio flow working)

**Action on Pi:**
```bash
python phase3_test.py
```

**Expected Behavior:**
1. Initial prompt: "Press Enter, then speak..."
2. Send audio to Gemini
3. Receive & play response
4. **Display:** "Listening for follow-up (10 seconds)..."
5. **If you speak again within 10 seconds:**
   - Send audio to Gemini
   - Receive & play next response
   - Repeat step 4 (continue following up)
6. **If 10 seconds of silence:**
   - Display: "No follow-up detected, returning to standby"
   - Exit conversation loop

**Success Criteria:**
- [ ] Follow-up listening starts after first response completes
- [ ] VAD (voice activity detection) detects human speech within 10s window
- [ ] Silence timeout accurately triggers after 10 seconds
- [ ] Multi-turn conversation works (at least 2 exchanges)
- [ ] No audio dropouts or synchronization issues

**If Phase 3 Fails:**
- **Timeout too short/long:** Adjust `FOLLOWUP_TIMEOUT_SECONDS` in `.env`
- **VAD not detecting speech:** Check VAD sensitivity in phase3_test (may vary by model)
- **Audio sync issues:** Verify arecord/aplay are running on correct device

**Outcome:**
- Confirm timeout duration works for your use case (10s default may need adjustment)
- Note any VAD tuning needed (sensitivity, silence threshold)

---

## 5. TEST OLED DISPLAY & BUTTON (PHASE 4)

**Objective:** Add hardware UI feedback and button-led interaction.

**Prerequisites:**
- Phase 3 passed (follow-up timeout working)
- OLED display connected and verified (I2C 0x3C)
- GPIO17 button connected and verified

**Action on Pi:**
```bash
python phase4_test.py
```

**Expected Behavior:**
1. OLED displays: "POCKETBOT V4" title, "STANDBY" state
2. Wait for button press
3. **Button pressed:**
   - Display: "LISTENING"
   - Record audio
   - Display: "PROCESSING"
   - Send to Gemini
   - Display: "RESPONDING"
   - Play audio
   - Display: "LISTENING" (follow-up phase, Phase 3 logic)
4. **After 10s silence:**
   - Display: "STANDBY"
   - Return to Step 2

**Success Criteria:**
- [ ] OLED display initializes without I2C errors
- [ ] Display shows state changes correctly
- [ ] Button press detected (account for inverted polarity)
- [ ] No display flicker or garbage characters
- [ ] State transitions happen in correct order
- [ ] Full button → listen → process → speak → follow-up loop works

**If Phase 4 Fails:**
- **OLED not displaying:** Check I2C address (expected 0x3C), connection, permissions
- **Button not detected:** Check GPIO17 polarity, `pull_up=True`, inverted logic (`not button.is_pressed`)
- **Display flicker:** Reduce refresh rate or check I2C clock speed

**Outcome:**
- Confirm OLED feedback is clear and helpful
- Note any button debounce tuning needed
- Verify display refresh rate is acceptable (no flicker)

---

## 6. TEST MEMORY, PERSONA, TOOLS (PHASE 5)

**Objective:** Full integration test with Buddy's personality, local memory, and tool declarations.

**Prerequisites:**
- Phase 4 passed (OLED and button working)
- Gemini API available

**Action on Pi:**
```bash
python phase5_test.py
```

**Expected Behavior:**
1. OLED shows "PHASE 5 TEST"
2. MemoryStore initializes:
   - Loads existing facts from `~/.local/share/pocketbot-v4/memory.json`
   - Runs `summarize_on_startup()` (if daily summary hour passed)
3. Wait for button press
4. **Button pressed:**
   - Buddy responds with persona (dry-witted, helpful, calm tone)
   - If facts exist, Buddy may reference them naturally
   - Tools (web_search, read_webpage) are available to Gemini
5. **Follow-up listening (Phase 3 logic):**
   - Continue conversation
   - Buddy maintains consistent personality
6. After 10s silence:
   - Local history saved (if enabled)
   - Return to STANDBY

**Success Criteria:**
- [ ] MemoryStore initializes without errors
- [ ] Buddy's responses match persona (dry-witted, concise, helpful)
- [ ] User-approved facts are referenced contextually (not all facts, only relevant ones)
- [ ] Tools (web_search, read_webpage) are declared and callable by Gemini
- [ ] Multi-turn conversation works with consistent personality
- [ ] Local history saved correctly (if `save_locally=True`)
- [ ] No API key or private audio logged

**If Phase 5 Fails:**
- **Facts not loaded:** Check `~/.local/share/pocketbot-v4/memory.json` exists and is valid JSON
- **Persona not apparent:** Check `BUDDY_PERSONA` in `pocketbot/persona.py`, system instruction assembly
- **Tools not called:** Verify tool declarations in phase5_test, Gemini model supports function calling
- **History save fails:** Check directory permissions, disk space, temp file issues

**Outcome:**
- Confirm Buddy's personality is consistent and appropriate
- Verify fact sharing is opt-in and user-controlled
- Note any tools that should be added for future phases
- Document local history performance (file size, write latency)

---

## 7. INTEGRATE PHASES INTO MAIN.PY (PRODUCTION HANDOFF)

**Objective:** Merge all phase tests into a single, polished entry point.

**Current State:**
- `main.py` is a Phase 0 skeleton that just prints status
- `phase1_test.py` through `phase5_test.py` are standalone tests

**Action:**
1. **Design state machine:**
   ```
   STANDBY
     ↓ [button press]
   LISTENING → PROCESSING → RESPONDING
     ↓ [turn complete]
   FOLLOWUP_LISTEN (10 seconds)
     ↓ [timeout or end of input]
   STANDBY
   ```

2. **Refactor phase tests:**
   - Extract core logic from each phase test into reusable modules
   - Remove print statements in favor of logging (config.LOG_LEVEL)
   - Add error recovery and graceful degradation

3. **Write main.py:**
   ```python
   import logging
   from pocketbot.application import PocketbotApp  # (new module)
   
   if __name__ == "__main__":
       app = PocketbotApp()
       app.run()  # Runs state machine
   ```

4. **Test production build:**
   ```bash
   cd /path/to/pocketbot-v4
   python main.py
   # Should run full conversation loop until Ctrl-C
   ```

**Acceptance Criteria:**
- [ ] `python main.py` runs the full Phase 1–5 conversation loop
- [ ] State machine transitions are correct and logged
- [ ] All hardware features (button, OLED, audio, memory) work together
- [ ] Error messages are helpful and actionable
- [ ] Graceful shutdown on Ctrl-C (clean up subprocess, close OLED, etc.)
- [ ] No Python exceptions or unhandled errors
- [ ] Logging output is clean (not spammy, appropriate level)

**Outcome:**
- Production-ready main application entry point
- Transition from individual phase tests to unified application
- Ready for systemd service configuration (future)

---

## 8. PLAN PHASE 6–8 (OPTIONAL, FUTURE)

**Phase 6: Tools (Timers, Weather, etc.)**
- Extend `tools/internet.py` with more Gemini tool declarations
- Implement local timer/alarm functionality
- Fetch weather data (free API: OpenWeatherMap, Weather.gov, etc.)
- Integrate tool call handlers in conversation loop

**Phase 7: Session & Quota Reliability**
- Track Gemini API quota usage
- Graceful handling of quota exhaustion (stop, don't fall back to paid)
- Session persistence across restarts
- Error recovery and retry logic

**Phase 8: Phone & Audi Integration**
- Bluetooth or USB connection to car phone system (future feature)
- Audi integration (car status, navigation, music control) — if feasible
- OBD-II or CAN bus integration (future, requires hardware)

---

## QUICK REFERENCE: COMMAND CHECKLIST

### Setup (Local or Pi)
```bash
git clone https://github.com/dutche007/RASPIAI.git
cd RASPIAI
python3 -m venv venv
source venv/bin/activate
pip install -r requirements.txt
cp .env.example .env
# Edit .env to add GEMINI_API_KEY
```

### Phase Testing
```bash
# Phase 1: Gemini connection (no hardware)
python phase1_test.py

# Phase 2: Mic → Gemini → Speaker (on Pi)
# (after SSH into Pi)
python phase2_test.py

# Phase 3: Follow-up timeout
python phase3_test.py

# Phase 4: OLED & Button
python phase4_test.py

# Phase 5: Memory, persona, tools (full integration)
python phase5_test.py

# Production: Main application
python main.py
```

### Hardware Verification (on Pi)
```bash
# Check audio devices
arecord -l
pactl list short sinks

# Check I2C devices (expect OLED at 0x3C)
i2cdetect -y 1

# Check GPIO button
python -c "from gpiozero import Button; b = Button(17, pull_up=True); print('Pressed' if not b.is_pressed else 'Released')"

# Check boot config
grep -E "dtoverlay|dtparam" /boot/firmware/config.txt | grep -E "i2s|i2c|googlevoicehat"
```

### Configuration
```bash
# View current config
grep -E "^[A-Z_]+" config.py

# Override via .env
export GEMINI_LIVE_MODEL="gemini-3.8-live"
export FOLLOWUP_TIMEOUT_SECONDS=15
python phase2_test.py
```

### Troubleshooting
```bash
# Check logs
cat logs/*.log

# Debug audio
arecord -D plughw:0,0 -f S16_LE -r 16000 -c 1 -t raw test.wav
# (Ctrl-C after a few seconds, then play)
aplay test.wav

# Debug I2C
i2cdetect -y 1
i2cget -y 1 0x3C  # Read from OLED at 0x3C

# Debug GPIO
python -c "from gpiozero import Button; b = Button(17, pull_up=True); b.when_pressed = lambda: print('PRESSED'); b.wait_for_release()"
```

---

## NOTES & REMINDERS

1. **API Key Safety:**
   - Never commit `.env` or hardcode API keys
   - `.gitignore` should include `.env`, `*.log`, `data/`
   - Use environment variables only (via `.env` or OS)

2. **Hardware Safety:**
   - Do not change Pi boot config without approval
   - Do not modify I2S, GPIO, I2C, or OS packages without testing
   - Always SSH into Pi; do not physically modify hardware in car without parking

3. **Free Tier Only:**
   - No billing, no paid model fallback
   - If quota exhausted, stop gracefully
   - Re-check Gemini pricing/model availability regularly

4. **Testing Sequence:**
   - Always run Phase 1 first (verify Gemini connection)
   - Run phases in order (1 → 2 → 3 → 4 → 5)
   - Each phase builds on previous; skip only if confident

5. **Documentation:**
   - After each phase, document results and any tuning needed
   - Keep hardware configuration notes for future reference
   - Report quota usage and latency metrics

---

## ACCEPTANCE SIGN-OFF

After each phase passes its criteria, confirm completion:

- [ ] **Phase 1 (Gemini):** Model ID ____________, API version ____________
- [ ] **Phase 2 (Audio):** Mic device ____________, Speaker device ____________
- [ ] **Phase 3 (Follow-up):** Timeout ____________ seconds, VAD tuned: Yes/No
- [ ] **Phase 4 (UI):** OLED address 0x3C, Button GPIO17, States display correctly
- [ ] **Phase 5 (Memory):** Persona active, Facts stored, Tools declared
- [ ] **Main App:** `python main.py` runs full conversation loop successfully

---

**Next Step:** Choose the starting phase based on your current progress and hardware availability. Begin with **Phase 1** if you have an API key and network connection.
