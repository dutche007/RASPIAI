# POCKETBOT V4 — VS CODE / COPILOT HANDOVER
**Prepared:** 7 December 2026  
**Project:** Pocketbot / Buddy  
**Purpose:** Clean software rebuild using the existing Raspberry Pi hardware and Gemini Live native audio-to-audio.

---

## 1. Mission and non-negotiable decisions

Build **Pocketbot v4** as a clean, modular Python project in a **new Git repository**. Retain the existing hardware. Do not patch, overwrite, rename, delete or otherwise disturb v3.

The first objective is a natural spoken conversation, not a feature-rich assistant:

> Press the physical button → speak → Buddy answers aloud → speak again without pressing the button.

Only after that works reliably should OLED behaviour, wake word, memory, tools, phone integration and Audi integration be migrated.

### Hard constraints

1. **No paid services. Zero spend.**
   - Gemini API free tier only.
   - Do not enable billing or upgrade the Google AI Studio/API project to a paid tier.
   - Do not use paid endpoints, paid hosting, paid speech services, paid map/search grounding or pay-as-you-go services.
   - No automatic fallback to a paid model/provider.
   - If the free quota is exhausted, stop API use, give a brief local status indication and wait for the quota to become available again.
   - Do not silently switch model IDs. Any alternate free model must be deliberately configured and tested by the user.
2. **Protect v3.** It remains an untouched fallback and reference.
3. **Inspect before changing hardware configuration.** Do not change I2S, ALSA, GPIO, I2C, boot config, button polarity or OS packages without a specific reason and user approval.
4. **Never expose secrets.** Never print, log, commit or place API keys in source code. Use `.env`, permissions appropriate to the Pi, and `.gitignore`.
5. **No false claims.** Distinguish code tests, simulated tests and tests actually performed on the Pi/hardware.
6. Keep the Pi Zero 2 W lightweight. No local LLM, heavyweight vector database or unnecessary framework.
7. The user wants complete, staged, copy-pasteable instructions and a clear report after each phase. Do not make a large unreviewed change-set.

---

## 2. Existing hardware — retain

The known v3 hardware baseline is:

- Raspberry Pi Zero 2 W, 512 MB RAM.
- Raspberry Pi OS Lite 64-bit / Debian 13.
- Python 3.13.
- INMP441 I2S microphone.
- MAX98357A I2S amplifier and speaker.
- SSD1306 OLED, 128x64, I2C address `0x3C`, with animated pixel eyes.
- Physical button on GPIO17.
- USB power for the Pi in the car.
- Headless development using VS Code Remote SSH and Git.

### Existing configuration details to preserve

- I2S audio overlay currently used: `dtoverlay=googlevoicehat-soundcard`.
- Existing boot configuration includes `dtparam=i2c_arm=on`, `dtparam=i2s=on`, and I2C at 400 kHz.
- `i2c-dev` is loaded through `/etc/modules-load.d/`.
- Existing Python virtual environment needed `include-system-site-packages = true` for OS-provided `lgpio`.
- **Button polarity is inverted:** physical press appears as RELEASED. Existing working logic uses `not button.is_pressed` with `pull_up=True`. Do not “correct” this without testing.
- Existing SSH/repository details from v3: user `bob`, old repo `~/pocketbot`. The user will create a new repository for v4; ask for its actual path/remote only when needed. Do not assume the new GitHub URL.

Before hardware integration, inspect the actual Pi configuration and current audio device names. Do not assume these details are still unchanged.

---

## 3. Existing v3 software — reference, not a template to copy wholesale

The previous v3 architecture used:

- Groq Whisper `whisper-large-v3-turbo` for speech recognition.
- Groq LLM `openai/gpt-oss-20b`.
- Edge TTS `en-GB-SoniaNeural`.
- Piper fallback voice `en_GB-southern_english_female-low`.
- OLED animations, thinking cues, audio amplitude face pulse and chirps.
- Button and PocketSphinx wake word (“Buddy”).
- Persona, conversation history/facts, remember/forget and mood.
- Local time, timers/alarms, Ipswich weather and world-city time.
- Approximately 25 unit tests and Python compile checks were previously reported as passing.

The v3 implementation had operational items not yet fully verified, including systemd boot/restart, shutdown/reset helpers, persistence, wake animation, alarm dismissal, TTS fallback, idle/thinking/lipsync, SD backup and spare-SD recovery. Do not assume these are complete.

Use v3 only to inspect and selectively migrate proven components. Do not copy its sequential speech pipeline into v4.

---

## 4. New speech architecture — Gemini Live native audio-to-audio

### Primary candidate model

Use the current Gemini Live native audio model:

```text
gemini-3.8-live
```

This is the initial candidate, not a promise that the model will remain available or that its free quotas will suit daily use. Verify model availability, free-tier access and the current SDK behaviour before writing the full application.

Google's current pricing documentation lists Gemini 3.8 Live input and output as free on the Gemini API Free Tier. It also states that free-tier content may be used to improve Google's products. Free access is limited by quotas/rate limits and is not unlimited. Re-check official documentation at implementation time.

Official references:
- Pricing: https://ai.google.dev/gemini-api/docs/pricing
- Live API overview: https://ai.google.dev/gemini-api/docs/live
- Live API capabilities: https://ai.google.dev/gemini-api/docs/live-guide
- Live API session management: https://ai.google.dev/gemini-api/docs/live-session
- Python GenAI SDK: https://googleapis.github.io/python-genai/
- Google Gemini Live examples: https://github.com/google-gemini/gemini-live-api-examples

Use Google's supported Python GenAI SDK (`google-genai`) and its asynchronous Live API interface if confirmed compatible with the chosen model/API version. Do not write an unofficial WebSocket implementation unless the official SDK proves unsuitable and the user approves that decision.

### Audio format

Current Live API documentation specifies:
- Input: raw 16-bit PCM, mono, 16 kHz, little-endian.
- Output: raw 16-bit PCM, mono, 24 kHz, little-endian.
- Stateful WebSocket connection.

The hardware capture/playback layer must convert and validate formats as required. Do not assume the ALSA device natively runs at the API sample rates. Measure and test the actual capture/playback path.

### Important model/API caveats

- Native audio models use `response_modalities=["AUDIO"]`. If text transcripts are useful for diagnostics/OLED, explicitly enable supported input/output audio transcription features; don't assume audio responses automatically include readable text.
- Handle every content part in each server event. Audio chunks and transcription may arrive together.
- Gemini Live supports barge-in/interruption, automatic voice activity detection (VAD), tool/function calling, and session-management features. These still need hardware testing.
- The official docs currently describe a 128k-token context window for native-audio output models and an approximate 15-minute audio-only session limit without session-management extensions. Session management can extend usage. Do not hard-code an assumed 10-minute daily limit.
- Use session resumption/context compression only after a basic session works. Verify exact supported configuration for `gemini-3.8-live` in the current SDK/docs.
- The Live API and some model IDs are preview/evolving services. Log model ID, SDK version, connection events and error codes, but never keys or raw private audio.
- The official free tier says user content may be used to improve Google products. Make this clear in setup documentation.

### Model selection policy

Keep the model ID in one configuration setting, not scattered through source files:

```env
GEMINI_LIVE_MODEL=gemini-3.8-live
```

Do not silently fall back to `gemini-3.1-flash-live-preview`, `gemini-4-live` or any other model. If the chosen model is unavailable or unstable, stop and report the error. The user can then decide whether to test another model that is explicitly verified as free on the user's API project.

---

## 5. Conversational behaviour — agreed requirements

The desired Buddy behaviour:

1. A button press or wake word starts a conversation.
2. Buddy listens to the user's spoken request.
3. Gemini Live responds with generated audio.
4. After Buddy finishes speaking, the microphone becomes available again automatically.
5. A **10-second follow-up inactivity timeout** starts after Buddy's reply.
6. If the user starts speaking before the timeout, let them finish; do not cut them off at 10 seconds.
7. Every user turn / Buddy reply resets the follow-up timer.
8. If no speech occurs for 10 seconds, end active conversation and return to standby.
9. Wake word and button remain available in standby.
10. Buddy should be proactive and conversational, with relevant follow-ups where natural, but must not end every response with a question.
11. Clear temporary conversation state on timeout as appropriate, but preserve durable local memory/facts.
12. Keep initial audio operation **half-duplex**: do not send microphone audio while Buddy is playing audio. Clear stale capture buffers before reopening the microphone. This prevents Buddy hearing itself.
13. Add full interruption/barge-in only after the basic half-duplex loop is reliable. Gemini supports interruption, but echo cancellation and hardware behaviour need testing.
14. Avoid fixed maximum utterance lengths unless required by API constraints. Silence detection should determine when a user has finished.

The ten-second timeout is a conversation standby rule, not a maximum time allowed for the user to speak.

---

## 6. Car and phone architecture — preserve the agreed direction

Target vehicle: 2019 Audi A5 petrol 2.0, Standard MMI.

The Pi is USB-powered and intended to sit in the cup holder. The user has decided:

- **The Android phone handles all in-car audio** — Buddy voice and YouTube/music — through the Audi's Bluetooth audio connection.
- Do not make the Pi compete with the phone for the Audi's Bluetooth audio connection.
- The user wants to ask Buddy to play something and have it play on YouTube on the phone through the Audi.
- A button press is intended to help prompt Buddy when music/road noise is loud.
- Phone GPS can later supply location for “where am I?”, local facts, nearby pubs and navigation.
- Prioritise speaking and responding before car controls, GPS, music, maps or a dashboard app.

Design an audio output abstraction so the first prototype can play Gemini output through the Pi's existing amplifier/speaker for bench testing, while the eventual in-car output can be routed through the phone. Do not lock the final Pi-to-phone transport until the core voice loop is proven. Investigate a simple local phone bridge later; don't introduce Bluetooth pairing complexity into the first milestone.

The Pi's microphone remains the primary input for the first prototype. Do not assume the phone can access the Pi microphone or vice versa without an explicit bridge design.

---

## 7. Proposed v4 project layout

Start small. The following is a target structure, not a requirement to create every empty file on day one.

```text
pocketbot-v4/
├── main.py
├── config.py
├── requirements.txt
├── .env.example
├── .gitignore
├── README.md
├── docs/
│   ├── BUILD_PLAN.md
│   ├── HARDWARE_NOTES.md
│   └── TEST_RESULTS.md
├── hardware/
│   ├── __init__.py
│   ├── microphone.py
│   ├── speaker.py
│   ├── button.py
│   └── oled.py
├── audio/
│   ├── __init__.py
│   ├── capture.py
│   ├── playback.py
│   └── audio_buffer.py
├── realtime/
│   ├── __init__.py
│   ├── gemini_client.py
│   ├── session.py
│   └── events.py
├── buddy/
│   ├── __init__.py
│   ├── persona.py
│   ├── conversation.py
│   └── memory.py
├── tools/
│   ├── __init__.py
│   ├── timers.py
│   ├── weather.py
│   ├── location.py
│   ├── places.py
│   └── navigation.py
├── data/
│   └── .gitkeep
├── logs/
│   └── .gitkeep
└── tests/
    ├── test_config.py
    ├── test_conversation.py
    └── test_audio_buffer.py
```

Keep dependencies minimal. Avoid installing every planned feature's dependencies up front.

---

## 8. Build phases and acceptance criteria

### Phase 0 — repository and environment safety

- Confirm the new repo path and that it is separate from `~/pocketbot`.
- Create a clean Python project and virtual environment.
- Create `.gitignore` before any secrets or runtime data are added.
- Add `.env.example` with placeholders only.
- Pin or constrain dependencies after checking compatibility with Python 3.13 / Pi Zero 2 W.
- Record OS, Python, available RAM, CPU architecture and audio device names.
- Do not change boot config or hardware drivers.

**Pass:** clean repo, venv works, no secrets committed, v3 untouched.

### Phase 1 — Gemini Live connection proof (no microphone yet)

- Install and test `google-genai`.
- Read API key from environment.
- Connect to `gemini-3.8-live` using the current documented Live API.
- Send a short text test message through the Live session and receive a response. Use audio response modality where appropriate; if text-only test is not supported by the selected native-audio model, use a short known PCM sample for the initial test.
- Log connection, first-response latency, model ID and error class.
- Confirm the project is on the free tier and no billing is enabled.
- Test graceful handling of invalid key, network loss, model unavailable and quota/rate-limit errors.

**Pass:** repeatable connection and response using the free tier, no paid fallback, no key leakage.

### Phase 2 — microphone to Gemini to speaker

- Inspect current ALSA/I2S configuration and test capture/playback independently.
- Capture mono 16-bit PCM at 16 kHz (resample safely if hardware capture rate differs).
- Stream microphone audio using the SDK's documented real-time input method in small chunks.
- Receive 24 kHz PCM audio output.
- Use a bounded audio queue and separate receive/playback workers. Do not block the network receive loop while playing audio.
- Handle partial chunks, queue underflow/overflow, playback stop and buffer clearing.
- Begin half-duplex: stop/disable mic capture during Buddy playback, clear buffers, then resume capture.
- Record timings: button-to-capture, end-of-speech-to-first-audio, playback completion, dropped chunks, CPU and memory.
- Keep secrets and raw audio out of logs.

**Pass:** user speaks into INMP441 and hears a complete Gemini audio response from the MAX98357A speaker, repeatedly, without stutter or self-triggering.

### Phase 3 — continuous natural conversation

- Implement the ten-second follow-up timeout.
- Automatically reopen listening after every Buddy response.
- Let the user finish speaking even if the ten-second timer is close to expiring.
- Reset timer after every completed exchange.
- Return to standby on inactivity.
- Add clear state machine: `STANDBY`, `LISTENING`, `THINKING/WAITING`, `SPEAKING`, `RECONNECTING`, `QUOTA_LIMITED`, `ERROR`.
- Test silence, long user utterances, pauses mid-sentence, repeated turns, button presses and network drops.
- Only then test Gemini barge-in/interruptions. Do not attempt full duplex until half-duplex is reliable.

**Pass:** the core target works: press once, speak, Buddy responds, speak again without another press, and standby occurs after ten seconds of no follow-up speech.

### Phase 4 — OLED, button and wake word

- Migrate the existing OLED driver and expressions selectively.
- Preserve known GPIO17 polarity and verify the physical button.
- Add state display: standby/listening/thinking/speaking/reconnecting/quota-limited.
- Migrate PocketSphinx wake word only after button-led conversation is reliable.
- Keep wake-word listening lightweight and avoid unnecessary continuous network audio when idle.

**Pass:** hardware controls and OLED reflect actual application state without destabilising audio.

### Phase 5 — personality and local memory

- Migrate Buddy persona and concise conversational style.
- Single-user assistant; all memory is local to the Pi (JSON files, atomic writes, no cloud).
- Conversation history is saved by default on every turn; durable facts are stored separately from dated conversation history.
- User can say "forget that" to remove a fact; explicit confirmation before deletion.
- When history reaches a configurable size limit, create a dated concise summary and retain the original history locally (never delete raw history).
- Summarization runs daily when possible, or at next startup if the Pi was off.
- At session start, inject only relevant saved facts and recent summaries into Gemini context — never the full archive.
- Provide a clear way to inspect and delete stored memories (CLI command or file).
- Never rely on Gemini session context as the only store of important information.
- Do not upload all stored facts automatically; inject only relevant, user-approved context.

**Pass:** selected facts persist across restarts and are available in later sessions; timeout does not erase durable memory; history summarization keeps context bounded.

### Phase 6 — tools (after voice is stable)

Gemini Live function calling can request tools, but Pocketbot's Python code must validate and execute them. Do not let model output directly run shell commands.

Potential tools:
- Local timers and alarms.
- Weather via Open-Meteo (check current free-use terms and rate limits).
- Location from Android phone later.
- Nearby places using OpenStreetMap-derived sources subject to each service's usage policy.
- Route planning later; live traffic may require a separate provider and must not introduce paid usage.
- System status commands using strict allowlists only.

Do not enable Google Search grounding or Google Maps grounding by default. They may have paid-tier conditions/charges and are unnecessary for the first build. No external tools in Phase 1–3.

**Pass:** each tool has schema validation, timeout, error handling, unit tests and clear spoken success/failure response. Tool errors must not crash the Live session.

### Phase 7 — session and quota reliability

- Read and implement the current official session management guidance for the selected model.
- Handle server `goAway`, disconnects, session resumption handles and reconnect backoff where supported.
- Use context compression only after confirming support for the exact model and SDK version.
- Preserve a concise local conversation summary across reconnects where appropriate.
- Do not claim a fixed ten-minute daily allowance. Session/connection lifetime and free-tier quotas are different.
- Handle quota exhaustion by stopping further requests and entering `QUOTA_LIMITED`. Do not retry aggressively.
- Never switch to a paid tier or provider.
- Test a deliberately interrupted network connection and API quota/error response.

**Pass:** reconnection is controlled, no infinite retry loop, no duplicated audio, no lost durable memory, and no paid request can be triggered by fallback logic.

### Phase 8 — phone and Audi integration

Only after the core voice loop is stable:
- Decide and document a simple Pi-to-Android bridge.
- Phone owns Audi Bluetooth audio for Buddy and YouTube/music.
- Avoid pairing Pi as a second Audi Bluetooth media source.
- Phone may provide GPS/location and later display a Buddy dashboard.
- Add “play this on YouTube” only after the voice system and phone bridge work.
- Do not start vehicle control/diagnostic features in this phase.

**Pass:** Buddy audio is heard through the Audi using the phone's audio path, and YouTube/music can coexist under phone control without Bluetooth profile conflicts.

---

## 9. Diagnostics and logging

Use structured, privacy-conscious logs with timestamps and state changes.

Useful fields:
- app version / Git commit
- model ID and SDK version
- session connected/disconnected/resumed
- state transitions
- capture start/end and audio sample rate
- first response audio timestamp
- playback start/end
- queue size/underflow/overflow
- API error category and HTTP/WebSocket status
- reconnect attempts and delay
- quota-limited state

Never log:
- API keys or `.env` contents
- raw microphone audio
- unnecessary personal conversation content
- complete memory database contents

Provide a local diagnostic command or `journalctl` instructions when systemd is introduced. Do not configure a service until manual operation is stable.

---

## 10. Testing and reporting rules

For every phase:
1. State exactly which files will be created/changed.
2. Make the smallest useful change.
3. Run Python compile checks and relevant unit tests.
4. Run mock/fake tests before hardware tests where practical.
5. Give exact commands for the user to run on the Pi.
6. Clearly label what was tested on the development machine versus on the Pi.
7. Report results, known failures and next phase.
8. Do not proceed to the next phase if the current acceptance criteria fail.

Tests should cover:
- audio format/sample-rate validation
- audio queue boundaries and shutdown
- state transitions
- ten-second follow-up timer
- interruption and stale buffer clearing
- quota errors and no-fallback guarantee
- network disconnect/reconnect
- tool schema validation
- local memory persistence

Do not create fake passing test results or mark hardware acceptance criteria complete without actual hardware evidence.

---

## 11. First instruction to VS Code Copilot

Start with **Phase 0 only**.

1. Inspect the new repository and confirm it is not the old `~/pocketbot` repository.
2. Read this handover fully.
3. Ask for the new repository path if it is not evident.
4. Produce a short proposed file list and environment plan.
5. Do not modify Raspberry Pi boot configuration, GPIO/I2S settings, system packages or v3.
6. Create only the clean project skeleton, `.gitignore`, `.env.example`, `README.md`, and initial documentation.
7. Do not implement Gemini connection or audio until Phase 0 is reviewed and accepted.

The user will create the new Git repository and provide its path/connection details.

---

## 12. Current official documentation checked for this handover

The following official Google pages were checked on 7 December 2026. Re-check them before implementation because model names, preview status, SDK interfaces, quotas and free-tier conditions can change.

- Gemini API pricing / model free-tier table: https://ai.google.dev/gemini-api/docs/pricing
- Live API overview and PCM formats: https://ai.google.dev/gemini-api/docs/live
- Live API capabilities, model comparison, session duration and context window: https://ai.google.dev/gemini-api/docs/live-guide
- Live API session management: https://ai.google.dev/gemini-api/docs/live-session
- Python GenAI SDK reference: https://googleapis.github.io/python-genai/
- Google Live API examples: https://github.com/google-gemini/gemini-live-api-examples

**Model starting point:** `gemini-3.8-live`  
**Python SDK starting point:** `google-genai` asynchronous Live API  
**Initial audio:** 16 kHz mono PCM16 input; 24 kHz mono PCM16 output  
**First milestone:** one-button-start, natural speech-to-speech, automatic follow-up listening  
**Hard commercial rule:** free tier only; no billing, paid endpoints or paid fallback.
