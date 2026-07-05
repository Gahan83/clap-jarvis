# Desktop clap → voice command

Python script that listens to your default microphone. On a **double clap** it
records 4s of audio, transcribes it (free Google Web Speech, no API key), and
runs a matching local action. See `voice_commands.COMMANDS` to add/change commands.

## Setup

```bash
python3 -m venv venv && source venv/bin/activate
pip install -r requirements.txt
```

## Run

```bash
python jarvis.py
```

Double clap, then say a command within 4s, e.g. "take a screenshot". Ctrl+C to stop.

## Commands (v1)

| Say | Action |
| --- | --- |
| lock | lock screen |
| sleep | put Mac to sleep |
| mute / unmute | system volume |
| volume up / volume down | system volume |
| screenshot | save to `~/Desktop/jarvis_screenshot.png` |
| open spotify / open chrome / open cursor | launch app |

Matching strips filler words (the/please/can/could/you/to/my) before matching, so
"open the spotify", "open spotify please", "can you open spotify" all work.
`open` commands match by app keyword (`APP_ALIASES` dict in `voice_commands.py`) —
add a new app in one line. Other commands match by substring in `COMMANDS`.

Swap the `COMMANDS`/`APP_ALIASES` tables in `voice_commands.py` for Home Assistant
REST calls once real smart-home devices exist — recording/transcription code
doesn't change.

## Roadmap / not covered yet

- Home Assistant integration (smart bulbs etc.) — parked until an HA instance exists.
- Wake word ("Jarvis") instead of clap.
- Offline/local speech-to-text (currently needs internet — Google Web Speech, no key).
- More commands (add to `COMMANDS` or `APP_ALIASES` in `voice_commands.py`).

## Tuning

Edit the constants at the top of `jarvis.py`:

| Constant      | Effect                                                            |
| ------------- | ----------------------------------------------------------------- |
| `SPIKE_RATIO` | Increase if you get false triggers; decrease if claps are missed. |
| `COOLDOWN_S`  | Minimum time between two detected claps.                          |
| `BLOCK_MS`    | Larger = slightly less CPU, a bit less precise timing.            |
| `MIN_RMS`     | Floor on how loud a block must be (helps in very quiet rooms).    |
| `SAMPLE_RATE` | Try `48000` if your device does not like `44100`.                 |

`JARVIS_INPUT_DEVICE` env var: force a mic by index or name substring
(list devices: `python -c "import sounddevice as sd; print(sd.query_devices())"`).

## Troubleshooting

- **Wrong or quiet mic:** script probes the default input at startup; if silent,
  it auto-selects the loudest working mic. Force one with `JARVIS_INPUT_DEVICE`.
- **No reaction to claps:** lower `SPIKE_RATIO` or clap closer to the mic.
- **Spam triggers:** raise `SPIKE_RATIO` or `COOLDOWN_S`.
- **"Could not understand audio":** speak clearly right after the double clap;
  needs internet (Google Web Speech). Swap for local Whisper if this gets flaky.
