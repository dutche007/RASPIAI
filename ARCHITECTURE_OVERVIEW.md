# POCKETBOT V4 — ARCHITECTURE OVERVIEW

## High-Level Architecture

```
┌────────────────────────────────────────────────────────────────────┐
│                      RASPBERRY PI ZERO 2 W                         │
│                                                                    │
│  ┌──────────────┐    ┌──────────────┐    ┌──────────────┐        │
│  │   BUTTON     │    │   OLED DISP  │    │  MICROPHONE  │        │
│  │   GPIO17     │    │  I2C (0x3C)  │    │  I2S (INMP)  │        │
│  └──────┬───────┘    └──────┬───────┘    └──────┬───────┘        │
│         │                   │                   │                 │
│         │       ┌───────────┴───────────┬───────┘                 │
│         │       │                       │                         │
│         │       ▼                       ▼                         │
│  ┌────────────────────────────────────────────┐                  │
│  │          POCKETBOT V4 APPLICATION          │                  │
│  │                                            │                  │
│  │  ┌──────────────────────────────────────┐  │                  │
│  │  │   config.py                          │  │                  │
│  │  │   - Environment vars                 │  │                  │
│  │  │   - Audio sample rates (16/24 kHz)   │  │                  │
│  │  │   - Timeouts (10-20s follow-up)      │  │                  │
│  │  │   - Memory limits, log level         │  │                  │
│  │  └──────────────────────────────────────┘  │                  │
│  │                                            │                  │
│  │  ┌──────────────────────────────────────┐  │                  │
│  │  │   pocketbot/memory.py                │  │                  │
│  │  │   MemoryStore                        │  │                  │
│  │  │   - Facts (name, preferences)        │  │                  │
│  │  │   - History (opt-in, local only)     │  │                  │
│  │  │   - Summaries (daily auto)           │  │                  │
│  │  │   - Atomic JSON writes               │  │                  │
│  │  │   ~/.local/share/pocketbot-v4/*.json │  │                  │
│  │  └──────────────────────────────────────┘  │                  │
│  │                                            │                  │
│  │  ┌──────────────────────────────────────┐  │                  │
│  │  │   pocketbot/persona.py               │  │                  │
│  │  │   - Buddy's personality              │  │                  │
│  │  │   - System instruction builder       │  │                  │
│  │  │   - Fact relevance filtering         │  │                  │
│  │  │   - Voice & tone definition          │  │                  │
│  │  └──────────────────────────────────────┘  │                  │
│  │                                            │                  │
│  │  ┌──────────────────────────────────────┐  │                  │
│  │  │   main.py (Phase 0 skeleton)         │  │                  │
│  │  │   - Currently prints status          │  │                  │
│  │  │   - Will integrate phase 1–5 logic   │  │                  │
│  │  │   - State machine (pending)          │  │                  │
│  │  └──────────────────────────────────────┘  │                  │
│  │                                            │                  │
│  │  ┌──────────────────────────────────────┐  │                  │
│  │  │   phase1_test.py (Gemini Connect)    │  │                  │
│  │  │   - API version negotiation          │  │                  │
│  │  │   - Free-tier availability check     │  │                  │
│  │  └──────────────────────────────────────┘  │                  │
│  │                                            │                  │
│  │  ┌──────────────────────────────────────┐  │                  │
│  │  │   phase2_test.py (Audio I/O)         │  │                  │
│  │  │   - arecord audio capture            │  │                  │
│  │  │   - Gain reduce (clipping prevent)   │  │                  │
│  │  │   - pactl/amixer volume control      │  │                  │
│  │  │   - Mic → Gemini → Speaker loop      │  │                  │
│  │  └──────────────────────────────────────┘  │                  │
│  │                                            │                  │
│  │  ┌──────────────────────────────────────┐  │                  │
│  │  │   phase3_test.py (Follow-up Timeout) │  │                  │
│  │  │   - 10-second inactivity listener     │  │                  │
│  │  │   - Return to standby on silence      │  │                  │
│  │  │   - Multi-turn conversation logic    │  │                  │
│  │  └──────────────────────────────────────┘  │                  │
│  │                                            │                  │
│  │  ┌──────────────────────────────────────┐  │                  │
│  │  │   phase4_test.py (UI & Button)       │  │                  │
│  │  │   - OLED display state feedback      │  │                  │
│  │  │   - Button debounce (inverted logic) │  │                  │
│  │  │   - Wake word (pending)              │  │                  │
│  │  └──────────────────────────────────────┘  │                  │
│  │                                            │                  │
│  │  ┌──────────────────────────────────────┐  │                  │
│  │  │   phase5_test.py (Full Integration)  │  │                  │
│  │  │   - MemoryStore initialization       │  │                  │
│  │  │   - Persona + system instruction     │  │                  │
│  │  │   - VAD (voice activity detection)   │  │                  │
│  │  │   - Tool declarations (search, web)  │  │                  │
│  │  │   - Full audio+memory+persona loop   │  │                  │
│  │  └──────────────────────────────────────┘  │                  │
│  │                                            │                  │
│  │  ┌──────────────────────────────────────┐  │                  │
│  │  │   tools/internet.py                  │  │                  │
│  │  │   - web_search (Gemini tool)         │  │                  │
│  │  │   - read_webpage (Gemini tool)       │  │                  │
│  │  │   - Future: weather, timers, etc.    │  │                  │
│  │  └──────────────────────────────────────┘  │                  │
│  │                                            │                  │
│  └────────────────────────────────────────────┘                  │
│         │                   │                                     │
│         │                   ▼                                     │
│         │          ┌─────────────────┐                           │
│         │          │  SPEAKER        │                           │
│         │          │  MAX98357A I2S  │                           │
│         │          └─────────────────┘                           │
│         │                                                         │
│         ▼                                                         │
│  ┌────────────────────────────────────────────┐                  │
│  │      ETHERNET / WIFI (optional)            │                  │
│  │      (For deployment, logging, updates)    │                  │
│  └────────────────────────────────────────────┘                  │
│                       │                                           │
└───────────────────────┼───────────────────────────────────────────┘
                        │
                        ▼
            ┌───────────────────────────┐
            │   GOOGLE GEMINI API       │
            │   gemini-4-live (free)    │
            │                           │
            │  - Text Input             │
            │  - Native Audio I/O       │
            │  - System Instructions    │
            │  - Tool Calling           │
            │  - VAD (Voice Activity)   │
            └───────────────────────────┘
```

---

## Application Flow (Multi-Phase)

### Phase 1: Gemini Live Connection
```
Phase1Test
  └─> Try model (gemini-3.8-live / gemini-4-live)
      └─> Try API version (v1beta / v1alpha)
          └─> Send: "Say hello in one short sentence."
              └─> Receive & verify turn_complete
                  └─> Report success/fail
```

### Phase 2: Microphone → Gemini → Speaker
```
Phase2Test
  └─> start_capture() → arecord subprocess
      ├─> Read 1280 samples (80 ms @ 16 kHz)
      ├─> gain_reduce(data, factor=0.6)  [prevent clipping]
      ├─> Send to Gemini Live (chunks)
      ├─> Receive audio (24 kHz)
      ├─> set_output_volume() → pactl / amixer
      └─> Play audio via speaker
```

### Phase 3: Continuous Follow-Up
```
Phase3Test
  └─> Run Phase 2 (Mic → Gemini → Speaker)
      ├─> After Gemini response completes
      ├─> LISTEN SILENTLY for 10 seconds
      ├─> IF user speaks again:
      │   └─> Send to Gemini (continue conversation)
      └─> IF 10s silence:
          └─> Return to STANDBY
```

### Phase 4: OLED & Button UI
```
Phase4Test
  └─> Initialize OLED (luma.oled, I2C 0x3C)
      ├─> Show state: "STANDBY", "LISTENING", "PROCESSING", etc.
      ├─> Poll GPIO17 button
      ├─> Button press (inverted: not button.is_pressed)
      │   └─> Start capture
      │       └─> Send to Gemini
      │           └─> Play response
      │               └─> Phase 3 follow-up logic
      └─> Return to STANDBY (Phase 3 timeout)
```

### Phase 5: Memory, Persona, Tools (Full Integration)
```
Phase5Test
  └─> Initialize MemoryStore
      ├─> memory.summarize_on_startup() [daily auto-summary]
      ├─> Load BUDDY_PERSONA
      ├─> Build system_instruction(user_request, memory)
      ├─> Configure Gemini:
      │   ├─> Voice: "Charon" (prebuilt)
      │   ├─> VAD: HIGH sensitivity, 1200 ms silence threshold
      │   └─> Tools: web_search, read_webpage
      ├─> Full conversation loop:
      │   ├─> Button → Listen → Send chunks
      │   ├─> Receive + play Gemini response
      │   ├─> Record exchange (optional: save_locally=True)
      │   ├─> Follow-up timeout logic
      │   └─> Repeat until 10s inactivity
      └─> memory.set_model_sharing(fact_id, allowed=True)
          [Only approved facts sent to Gemini]
```

---

## Data Flow: Session Context

```
User Presses Button
  │
  ├─> Event: "BUTTON_PRESSED"
  │
  ├─> Display: "LISTENING"
  │
  ├─> start_capture()
  │   ├─> arecord subprocess
  │   └─> Read chunks (1280 samples, ~80 ms)
  │
  ├─> Send to Gemini Live (async streaming)
  │   │
  │   ├─> Build system instruction:
  │   │   ├─> BUDDY_PERSONA
  │   │   ├─> User-approved facts from MemoryStore
  │   │   └─> Keyword-matched context (3–5 facts max)
  │   │
  │   ├─> Send chunks with turn_complete=False initially
  │   │
  │   └─> Gemini processes & responds
  │
  ├─> Receive Gemini response (audio, 24 kHz)
  │   │
  │   ├─> Display: "RESPONDING" / show animated eyes
  │   │
  │   ├─> set_output_volume(factor)
  │   │
  │   └─> Play audio via speaker (aplay / paplay)
  │
  ├─> Display: "LISTENING" (follow-up phase)
  │
  ├─> Listen silently for 10 seconds
  │   │
  │   ├─> IF audio detected (VAD):
  │   │   ├─> Send chunks to Gemini
  │   │   └─> Repeat from "Send to Gemini Live"
  │   │
  │   └─> IF 10s silence:
  │       ├─> Record exchange (optional):
  │       │   ├─> user_text: captured audio transcript
  │       │   ├─> buddy_text: Gemini response
  │       │   └─> save_locally=True if enabled
  │       │
  │       └─> Return to STANDBY
  │           └─> Display: "STANDBY"
  │               └─> Wait for next button press
  │
  └─> End Session
```

---

## Memory & Fact Sharing

```
MemoryStore
  │
  ├─> Facts (confirmed only)
  │   ├─> remember(text, confirmed=True)
  │   │   ├─> User tells Buddy something (e.g., "My name is Alice")
  │   │   ├─> Buddy asks: "Save this?"
  │   │   ├─> User confirms
  │   │   └─> Fact saved to ~/.local/share/pocketbot-v4/memory.json
  │   │
  │   ├─> auto_remember(utterance)
  │   │   ├─> Extract patterns:
  │   │   │   ├─> "my name is [X]"
  │   │   │   └─> "i prefer/like/love [X]"
  │   │   └─> Save automatically (after user approval)
  │   │
  │   ├─> set_model_sharing(fact_id, allowed=True, confirmed=True)
  │   │   ├─> User approves: "Share this with Buddy?"
  │   │   └─> Fact marked for model context
  │   │
  │   └─> list_facts()
  │       └─> Return all facts (user admin view)
  │
  ├─> History (opt-in, local only)
  │   ├─> record_exchange(user_text, buddy_text, save_locally=True)
  │   │   ├─> Saves to ~/.local/share/pocketbot-v4/history.json
  │   │   └─> Keeps last N exchanges (configurable)
  │   │
  │   └─> clear_history(confirmed=True)
  │       └─> Wipe local history (requires user confirmation)
  │
  └─> Summaries (daily auto)
      ├─> summarize_on_startup()
      │   ├─> Check if daily_hour (default 3 AM) has passed
      │   ├─> If yes: compress old history into summary
      │   │   ├─> Save to ~/.local/share/pocketbot-v4/summaries.json
      │   │   └─> Delete old history entries
      │   └─> Free up memory for new conversations
      │
      └─> get_latest_summaries(limit)
          └─> Retrieve recent summaries for context
```

---

## Persona & System Instruction Assembly

```
build_system_instruction(user_request, memory, include_memory=True)
  │
  ├─> Section 1: BUDDY_PERSONA
  │   ├─> "You are Buddy: helpful, dry-witted, slightly eccentric."
  │   ├─> "Calm, low-register male voice."
  │   ├─> "In Otto (2019 Audi A5), but don't overemphasize the car."
  │   └─> "Clear: no fake volume/reset/car-control claims."
  │
  ├─> Section 2: User-Approved Facts (if include_memory=True)
  │   ├─> memory.session_context(user_request)
  │   │   ├─> Keyword matching: find 3–5 relevant facts
  │   │   ├─> Filter: only facts with share_with_model=True
  │   │   └─> Return: "The user's name is Alice. Alice prefers concise answers."
  │   │
  │   └─> Never: send all facts, include private history, expose API key
  │
  └─> Result: System instruction for Gemini
      └─> Combined context guide (persona + relevant facts only)
```

---

## Configuration Hierarchy

```
Default (config.py hardcoded)
  ├─> GEMINI_LIVE_MODEL = "gemini-4-live"
  ├─> INPUT_SAMPLE_RATE = 16000
  ├─> OUTPUT_SAMPLE_RATE = 24000
  ├─> FOLLOWUP_TIMEOUT_SECONDS = 20
  ├─> MAX_HISTORY_ENTRIES = 100
  ├─> MAX_FACTS = 50
  └─> etc.
       │
       ▼ (overridden by environment)
       │
  .env file (untracked, local only)
  ├─> GEMINI_API_KEY = "your-key-here"
  ├─> GEMINI_LIVE_MODEL = "gemini-3.8-live"  # if different
  ├─> INPUT_SAMPLE_RATE = 16000
  └─> etc.
       │
       ▼ (overridden by OS environment)
       │
  OS environment variables
  ├─> export GEMINI_API_KEY="..."
  ├─> export LOG_LEVEL="DEBUG"
  └─> etc.
```

---

## Test & Integration Layers

```
Phase1Test: Gemini connection
  └─> Minimal dependencies, no hardware

Phase2Test: Mic → Gemini → Speaker
  └─> Requires: arecord, Gemini API, speaker output
  └─> Tests: audio flow, gain control, volume management

Phase3Test: Follow-up timeout
  └─> Extends Phase2: adds VAD, silence detection, timeout logic

Phase4Test: OLED & Button
  └─> Requires: GPIO, I2C, OLED display, button hardware
  └─> Tests: display state, button polling, inverted polarity

Phase5Test: Full Integration
  └─> Requires: all of above + MemoryStore, tools
  └─> Tests: persona, memory sharing, VAD, full conversation loop

Future:
  Phase6: Tools (timers, weather)
  Phase7: Session reliability & quota management
  Phase8: Phone & Audi integration
```

---

## Safety & Atomicity

```
MemoryStore Write Pattern (All Files):

1. Load existing JSON (or create if missing)
2. Modify in memory
3. Create temporary file (atomic_temp.json)
4. Write all data to temp file
5. Atomic rename: temp → target
   └─> If crash during write, temp is left behind (safe)
   └─> On next run, temp is cleaned or reprocessed

Error Handling:
  ├─> Malformed JSON → raise MemoryStoreError (never silent overwrite)
  ├─> Missing directory → create with owner permissions (0700)
  ├─> File permission errors → raise MemoryStoreError (safe-fail)
  └─> Partial write → temp file exists, next run detects & recovers

File Permissions (POSIX):
  ├─> Directory: 0700 (rwx------)
  └─> File: 0600 (rw-------)
```

---

## Phases at a Glance

| Phase | Prerequisite | Hardware Used | Test File | Integration |
|-------|--------------|---------------|-----------|-------------|
| 1 | None | None (network only) | phase1_test.py | Gemini connection |
| 2 | Phase 1 | Mic, Speaker, arecord | phase2_test.py | Audio I/O |
| 3 | Phase 2 | Mic, Speaker, timer | phase3_test.py | Follow-up timeout |
| 4 | Phase 3 | GPIO, I2C, OLED | phase4_test.py | Button & display |
| 5 | Phase 4 | All above + storage | phase5_test.py | Memory, persona, tools |
| 6 | Phase 5 | All above | (not yet) | Timers, weather tools |
| 7 | Phase 6 | All above | (not yet) | Quota, session reliability |
| 8 | Phase 7 | All above | (not yet) | Phone & Audi integration |

Each phase is independently testable and incrementally adds features while maintaining backward compatibility.
