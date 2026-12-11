# POCKETBOT V4 — PROJECT UNDERSTANDING REPORT

**Repository:** `dutche007/RASPIAI` (c:\RAS AI V4)  
**Date Analyzed:** 10 December 2026  
**Status:** Phase 0–5 skeleton, with Phase 5 (memory/persona) locally implemented but not yet integrated into the main conversation loop

---

## 1. PROJECT MISSION

**Goal:** Clean rebuild of an in-car voice assistant ("Buddy") for a **Raspberry Pi Zero 2 W** using **Gemini Live native audio-to-audio**.

**Core Interaction:**
1. User presses physical button on Pi
2. Speaks a request
3. Buddy responds aloud (via speaker)
4. Can continue conversation without pressing button again (10-second follow-up timeout)

**Non-Negotiable Constraints:**
- **Free Gemini API tier only** — no billing, no paid model fallback, no paid services
- **Keep v3 untouched** — do not modify, patch, or delete existing `~/pocketbot` v3 implementation
- **Never expose secrets** — API keys stay in `.env`, never committed
- **Hardware as-is** — do not change Pi boot config, I2S, GPIO, or system packages without approval
- **Complete, staged, copy-pasteable instructions** — no large unreviewed change-sets

---

## 2. HARDWARE BASELINE (Raspberry Pi Zero 2 W)

| Component | Details |
|-----------|---------|
| **CPU** | Raspberry Pi Zero 2 W (512 MB RAM) |
| **OS** | Raspberry Pi OS Lite 64-bit / Debian 13, Python 3.13 |
| **Microphone** | INMP441 I2S microphone |
| **Speaker** | MAX98357A I2S amplifier + speaker |
| **Display** | SSD1306 OLED, 128×64, I2C address `0x3C` |
| **Button** | GPIO17, inverted polarity (press → RELEASED state; use `not button.is_pressed` with `pull_up=True`) |
| **Audio I2S** | dtoverlay=googlevoicehat-soundcard |
| **Network** | USB power for Pi in car; headless SSH development via VS Code Remote SSH |

**Key Config Details to Preserve:**
- I2C: `dtparam=i2c_arm=on` at 400 kHz
- I2S: `dtparam=i2s=on`
- Module: `i2c-dev` loaded via `/etc/modules-load.d/`
- Python venv: requires `include-system-site-packages = true` for OS-provided `lgpio`

---

## 3. REPOSITORY STRUCTURE

```
c:\RAS AI V4
├── main.py                          # Phase 0 skeleton (no Gemini/audio yet)
├── config.py                        # Environment variable configuration
├── POCKETBOT_V4_VS_CODE_HANDOVER.md # Detailed phased build plan & constraints
├── README.md                        # Quick setup & 8-phase overview
├── requirements.txt                 # Python dependencies (google-genai, etc.)
├── .env.example                     # Template for API key & config
│
├── pocketbot/                       # v4 Python package
│   ├── __init__.py                  # (empty)
│   ├── memory.py                    # MemoryStore: local JSON fact/history storage
│   └── persona.py                   # Buddy persona & system instruction builder
│
├── phase1_test.py                   # Test: Gemini Live connection (api_version)
├── phase2_test.py                   # Test: microphone → Gemini → speaker
├── phase3_test.py                   # Test: continuous follow-up (10s timeout)
├── phase4_test.py                   # Test: OLED, button, wake word
├── phase5_test.py                   # Test: memory, persona, tools, voice config
│
├── tools/                           # Utility modules
│   └── internet.py                  # (web_search, read_webpage helpers)
│
├── audio/                           # (audio files, samples)
├── buddy/                           # (buddy-specific assets)
├── data/                            # Runtime data dir (memory.json, etc.)
├── docs/                            # Additional documentation
├── hardware/                        # Hardware setup notes
├── logs/                            # Runtime logs
├── realtime/                        # Real-time features
├── tests/                           # Unit tests
│
└── archive/                         # Older/exploratory scripts
    └── chk*.py, fix*.py             # Debug/fix attempts

```

---

## 4. BUILD PHASES ROADMAP

| Phase | Goal | Status |
|-------|------|--------|
| **0** | Repository & environment safety | ✅ Skeleton done |
| **1** | Gemini Live connection proof (no mic) | ✅ Test written (`phase1_test.py`) |
| **2** | Microphone → Gemini → speaker | ✅ Test written; Pulseaudio/ALSA volume control in test |
| **3** | Continuous conversation with 10s follow-up timeout | ✅ Test written |
| **4** | OLED, button, wake word | ✅ Test written; OLED display, button polling included |
| **5** | Personality & local memory | ✅ Code written (not yet integrated into live loop) |
| **6** | Tools (timers, weather, etc.) | ⏳ Not yet implemented |
| **7** | Session & quota reliability | ⏳ Not yet implemented |
| **8** | Phone & Audi integration | ⏳ Not yet implemented |

---

## 5. KEY CONFIGURATION (`config.py`)

**Environment Variables (from `.env` or OS):**

```python
GEMINI_LIVE_MODEL          # Default: "gemini-4-live" (may need update to current available model)
GEMINI_API_KEY             # Required; never committed
INPUT_SAMPLE_RATE          # Default: 16000 Hz
OUTPUT_SAMPLE_RATE         # Default: 24000 Hz
AUDIO_CHANNELS             # Default: 1 (mono)
AUDIO_SAMPLE_WIDTH         # Default: 2 (bytes, 16-bit)
FOLLOWUP_TIMEOUT_SECONDS   # Default: 20 (inactivity timeout before returning to standby)
LOG_LEVEL                  # Default: INFO

# Phase 5 memory config:
MAX_HISTORY_ENTRIES        # Default: 100
MAX_FACTS                  # Default: 50
MAX_SUMMARIES              # Default: 12
SUMMARY_DAILY_HOUR         # Default: 3 (3 AM local for daily summarization)
MEMORY_RETENTION_DAYS      # Default: 90
```

---

## 6. CORE MODULES

### **config.py**
Loads environment variables from `.env` using `python-dotenv`. Defines all configurable constants for audio, timeouts, model, and memory limits.

### **pocketbot/memory.py**
**MemoryStore class** — local, confirmed-only JSON storage:
- **Facts** (`MemoryFact`): durable personal details (name, preferences) stored in `~/.local/share/pocketbot-v4/memory.json`
  - `remember(text, confirmed=True)` — save a fact only after user confirmation
  - `list_facts()` — retrieve all facts
  - `auto_remember(utterance)` — extract durable patterns (name, preferences) from user input
  - `set_model_sharing(fact_id, allowed=True, confirmed=True)` — user approves sending specific facts to Gemini

- **History** (`HistoryEntry`): opt-in local conversation history (never added to model context automatically)
  - `record_exchange(user_text, buddy_text, save_locally=False)` — record after both parties speak
  - `clear_history(confirmed=True)` — wipe local history

- **Summaries** (`SummaryEntry`): daily auto-summaries of recent exchanges
  - `summarize_on_startup()` — condense old history if daily summary hour has passed
  - `get_latest_summaries(limit)` — retrieve recent summaries

**Key Design:**
- All writes use temporary file + atomic replacement to prevent corruption
- Malformed JSON raises error (safe-fail, do not silently overwrite)
- Files restricted to owner (`0700` dir, `0600` file on POSIX)
- Never exposes API keys or raw audio in logs

### **pocketbot/persona.py**
**BUDDY_PERSONA string**: Concise personality definition for Gemini system instructions.
- Dry-witted, helpful, slightly eccentric
- Calm, low-register male voice
- Aware of being in Otto (2019 Audi A5) but doesn't over-emphasize it
- Clear on what it can vs. cannot control (no fake volume/reset claims)

**build_system_instruction(user_request, memory, include_memory=True) → str**
- Assembles Buddy's persona + optionally 3–5 keyword-relevant facts approved for model sharing
- Prevents sending all facts; uses relevance matching
- Fact selection is explicitly configurable

---

## 7. PHASE TEST FILES

### **phase1_test.py** — Gemini Live Connection
- Tests `gemini-3.8-live` and `gemini-4-live` with both `v1beta` and `v1alpha` API versions
- Sends a simple text prompt: "Say hello in one short sentence."
- Verifies connection, message receipt, and turn completion
- **Purpose:** Confirm free-tier access and current SDK behavior before building full app

### **phase2_test.py** — Microphone → Gemini → Speaker
- Captures audio from Pi microphone (`arecord -D plughw:0,0`)
- Sends 1280-sample chunks (80 ms @ 16 kHz) to Gemini Live
- Receives Gemini audio response (at 24 kHz output) and plays via ALSA/PulseAudio
- **Audio flow:**
  - `start_capture()` → spawns `arecord` subprocess
  - `gain_reduce(data, factor)` → soft gain attenuation to prevent clipping
  - `set_output_volume(factor)` → attempts `pactl` or `amixer` volume control
  - `rms(data)` → compute RMS amplitude for gain tracking
- **Purpose:** End-to-end half-duplex audio test on hardware

### **phase3_test.py** — Continuous Follow-up (10-Second Timeout)
- Extends phase 2 with follow-up listening
- After Gemini responds, listens silently for `FOLLOWUP_TIMEOUT_SECONDS` (10 s)
- If user speaks again, continues conversation; if silent, returns to standby
- **Purpose:** Test multi-turn conversation logic

### **phase4_test.py** — OLED, Button, Wake Word
- Initializes OLED display (`luma.oled.ssd1306`) and shows Buddy state
- Polls GPIO17 button (inverted polarity)
- Integrates button press → capture → Gemini → speak loop
- **Purpose:** Add hardware UI elements and button-led interaction

### **phase5_test.py** — Memory, Persona, Tools, Voice Config
- **Full integration test** (most complex):
  - Initializes `MemoryStore` and loads Buddy persona
  - Calls `memory.summarize_on_startup()` on boot
  - Builds system instruction with user-approved facts
  - Configures Gemini voice (prebuilt voice "Charon")
  - Sets up automatic activity detection (VAD): start-of-speech HIGH sensitivity, 1200 ms silence timeout
  - Declares tool functions (`web_search`, `read_webpage`) for Gemini to call
  - Full conversation loop with OLED feedback
  - Calls `memory.record_exchange()` for opt-in history
- **Purpose:** Demonstrate full v4 architecture with memory, tools, and voice personality

---

## 8. CURRENT STATE: SKELETON WITH PHASE 5 COMPONENTS

**What is Done:**
- ✅ Configuration framework (`config.py`)
- ✅ Memory and fact storage (`pocketbot/memory.py`)
- ✅ Persona definition and system instruction builder (`pocketbot/persona.py`)
- ✅ Phased test files for phases 1–5 (all tests exist)
- ✅ Entry point scaffold (`main.py` — currently just prints phase info)

**What is NOT Yet Integrated into Main Loop:**
- 🔄 Memory, persona, and tools are defined but not wired into `main.py`
- 🔄 Phases 6 (tools), 7 (reliability), 8 (integrations) are planned but not coded
- 🔄 `main.py` does not yet run any phase; tests are standalone

**What Requires Verification on Hardware:**
- 🔍 Current available Gemini Live model ID (may differ from default)
- 🔍 Free-tier quotas and rate limits
- 🔍 Actual audio device names on Pi (`arecord -l`)
- 🔍 Button polarity confirmation (inverted → `not button.is_pressed`)
- 🔍 OLED I2C address confirmation (expected `0x3C`)
- 🔍 VAD (voice activity detection) latency and false-positive rates in car environment

---

## 9. DEPENDENCIES

**Key Python packages** (from `requirements.txt` context, not fully listed here):
- `google-genai` — Gemini API client (async, Live API support)
- `python-dotenv` — environment variable loading
- `gpiozero` — GPIO button handling
- `luma.core`, `luma.oled.device.ssd1306` — OLED display
- `Pillow` — image processing for OLED
- `aiohttp` or similar — async HTTP (for tools, web search)

**System packages on Pi** (do not modify without approval):
- `arecord` (ALSA audio capture)
- `amixer` (ALSA mixer)
- `pactl` (PulseAudio control)
- `lgpio` (via OS, not pip)

---

## 10. SAFETY & SECURITY NOTES

| Concern | Mitigation |
|---------|-----------|
| **API key exposure** | Stored in untracked `.env` only; never logged or committed |
| **Private audio in logs** | Audio data not logged; only RMS values and state changes |
| **Quota exhaustion** | Free tier only; if quota exhausted, stop gracefully (no fallback to paid) |
| **Hardware changes** | I2S, GPIO, I2C, boot config are read-only unless explicitly approved |
| **v3 codebase** | Treated as reference only; not modified or overwritten |
| **Malformed memory files** | Safe-fail: raise error, do not silently overwrite |

---

## 11. DEVELOPER WORKFLOW

### Setup (Local or Pi)
```bash
# Clone the repository
git clone https://github.com/dutche007/RASPIAI.git
cd RASPIAI

# Create virtual environment (Python 3.13 expected on Pi)
python3 -m venv venv
source venv/bin/activate  # or venv\Scripts\activate on Windows

# Install dependencies
pip install -r requirements.txt

# Configure
cp .env.example .env
# Edit .env to add GEMINI_API_KEY and verify model ID
```

### Testing a Phase (Before Hardware)
```bash
# Test Gemini connection (Phase 1)
python phase1_test.py

# After on-device: test mic → Gemini → speaker (Phase 2)
# (SSH into Pi, run phase2_test.py)
python phase2_test.py
```

### Running Main App
```bash
# Currently Phase 0 skeleton — prints status
python main.py

# After integration: will run full conversation loop (phases 1–5 merged)
```

---

## 12. NEXT STEPS (RECOMMENDED)

1. **Review & approve repository destination** — user creates new v4 repository or merges into existing one
2. **Phase 1 verification** — Run `phase1_test.py` to confirm current Gemini Live model ID and free-tier access
3. **Hardware verification** — On Pi, check audio devices, button polarity, OLED address
4. **Phase 2 on-device test** — Microphone → Gemini → speaker loop
5. **Integrate phases into main.py** — Merge phase-test logic into single entry point with state machine
6. **Phase 6–8 implementation** — Add tools, reliability, integrations as needed

---

## 13. FILE MANIFEST & PURPOSES

| File/Folder | Purpose |
|-------------|---------|
| `main.py` | Current entry point (Phase 0 skeleton) |
| `config.py` | Environment variable & constant configuration |
| `requirements.txt` | Python dependencies |
| `.env.example` | Template for secrets/config |
| `pocketbot/` | Core v4 package |
| `pocketbot/memory.py` | Local JSON fact & history storage |
| `pocketbot/persona.py` | Buddy personality & system instruction |
| `phase1_test.py` to `phase5_test.py` | Phased test/demo scripts |
| `tools/internet.py` | Web search / read webpage helpers |
| `POCKETBOT_V4_VS_CODE_HANDOVER.md` | Detailed phased build plan (23 KB, ~200 lines) |
| `README.md` | Quick start & 8-phase overview |
| `archive/` | Exploratory / debug scripts (not production) |
| `tests/` | Unit test framework |
| `data/`, `logs/`, `audio/`, `docs/`, `hardware/`, `realtime/` | Runtime & reference folders |

---

## SUMMARY

**Pocketbot v4** is a **clean, staged rebuild** of an in-car Raspberry Pi voice assistant using **free-tier Gemini Live native audio**. The project is organized into **8 phases**, with **Phase 0–5 code mostly skeleton or test**, and **Phases 6–8 planned but not yet coded**.

**Current state:**
- ✅ Configuration, memory, persona, and phased test files ready
- 🔄 Main application loop not yet integrated (still Phase 0 skeleton)
- 🔍 Hardware verification and Phase 1 connection test needed before proceeding

**Key principles:**
- Free Gemini API tier only
- No changes to v3 codebase
- Hardware as-is (unless approved)
- Complete, staged, copy-pasteable instructions
- Never expose secrets or private audio

**Next milestone:** Run Phase 1 connection test to confirm current Gemini Live model and free-tier availability.
