# Pocketbot v4

Clean rebuild of Pocketbot/Buddy using the existing Raspberry Pi hardware and
Gemini Live native audio-to-audio. Free tier only; no billing, paid endpoints or
paid fallback.

## Hardware (Pi Zero 2 W)

- Raspberry Pi Zero 2 W, 512 MB RAM
- Raspberry Pi OS Lite 64-bit / Debian 13, Python 3.13
- INMP441 I2S microphone
- MAX98357A I2S amplifier and speaker
- SSD1306 OLED, 128×64, I2C 0x3C
- Physical button on GPIO17 (inverted polarity)
- I2S overlay: dtoverlay=googlevoicehat-soundcard

## Project status

Phase 0 skeleton. No Gemini connection or audio implemented yet.
See `POCKETBOT_V4_VS_CODE_HANDOVER.md` for the full phased build plan.

## Setup

1. Copy `.env.example` to `.env` and add your Gemini API key.
2. Create and activate a Python virtual environment.
3. Install dependencies: `pip install -r requirements.txt`
4. Run: `python main.py`

For the Phase 5 hardware conversation, run `python phase5_test.py`. Its OLED
shows Buddy's animated face: relaxed while waiting, attentive when sound is
detected, thinking during requests, and animated during speech. The face idles
with occasional winks and eye rolls, and becomes sleepy in standby. These
gestures are visual only and do not change Buddy's personality or mood.

Buddy accepts "volume up", "volume down", and requests such as "set volume to
55 percent". Volume is software playback gain from 10% to 100%; up and down
change it by 20 percentage points. 100% is the original audio level, not an
amplification above it. Changes last until the program restarts.
The startup volume is 100%.

### News and webpages

Phase 5 can search news and read accessible articles using its existing Gemini
tools. News search uses SearXNG at `SEARXNG_URL` (default
`http://localhost:8080`), with Bing News RSS as a fallback; search queries are
sent to the selected provider. General news can also use BBC News RSS. Article
text is limited to 6,000 characters, with at most 12 page-fetch attempts per
conversation; up to eight pages are cached for that conversation. Paywalled or
inaccessible pages are reported rather than bypassed.

## Configuration

| Setting | Environment variable | Default |
|---|---|---|
| Model | `GEMINI_LIVE_MODEL` | `gemini-3.8-live` |
| API key | `GEMINI_API_KEY` | (required) |
| Input sample rate | `INPUT_SAMPLE_RATE` | `16000` |
| Output sample rate | `OUTPUT_SAMPLE_RATE` | `24000` |
| Follow-up timeout (s) | `FOLLOWUP_TIMEOUT_SECONDS` | `10` |
| Log level | `LOG_LEVEL` | `INFO` |

## Build phases

| Phase | Goal |
|---|---|
| 0 | Repository & environment safety |
| 1 | Gemini Live connection proof (no mic) |
| 2 | Microphone → Gemini → speaker |
| 3 | Continuous conversation with 10s follow-up timeout |
| 4 | OLED, button, wake word |
| 5 | Personality & local memory |
| 6 | Tools (timers, weather, etc.) |
| 7 | Session & quota reliability |
| 8 | Phone & Audi integration |

## Hard rules

- Free Gemini API tier only. No billing, no paid fallback.
- Never commit `.env` or API keys.
- Do not modify v3 (`~/pocketbot`).
- Do not change Pi boot config, GPIO/I2S, or system packages without approval.
"filePath">
C:\RAS AI V4\requirements.txt