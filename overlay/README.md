# SourceStrafe overlay (CS:S, Windows)

A practice overlay that sits under your crosshair and shows:

- **Turn-speed meter**: how fast you're turning compared with the optimal rate for your current speed. 100% is optimal. Green is 80–120%, orange means turn faster, red means turn slower. If your mouse is turning the opposite way to your strafe key, it shows **DESYNC**.
- **Switch timing**: each A↔D switch in ms (+ is dead air, − is overlap).
- **Key vs turn**: when your new key went down compared with your mouse changing direction (− early, + late, 0 means inside the turn).
- **Last 15 s**: sync %, median turn speed, dead-air %, median key/turn offset.

## How it works (and what it doesn't do)

- Your speed is read with Windows' built-in OCR from a small box of the screen around your speedometer. This is plain screen capture, the same thing recording software does.
- Your mouse and keys are read with Windows Raw Input. It only listens and has no hooks.
- The overlay is a separate, click-through, always-on-top window.
- It **never** opens, reads or writes the CS:S process, never injects a DLL and never sends any input.

That avoids everything VAC is known to look for. Nobody outside Valve can guarantee what VAC does, though, so use it at your own risk. Also check whether KSF's rules allow on-screen strafe aids during timed or record runs. A VAC ban isn't the only thing you could lose.

The exact crosshair-vs-velocity gauge from the browser trainer isn't possible here, because the screen doesn't show your direction of travel. The turn-speed meter is the closest thing to it.

## Setup

1. Install Python 3.10+ for Windows, then run: `pip install -r requirements.txt`
2. Run CS:S in **windowed or borderless windowed** mode (launch options `-windowed -noborder`). Fullscreen hides the overlay and blocks the capture.
3. Run `python sourcestrafe_overlay.py --calibrate` once. It creates `config.json` and writes `speed_region.png` / `speed_region_ocr.png` every second. Check that your speed number is inside the box and that the console prints the right number. If it doesn't, edit `speed_region` in `config.json` (`dx`/`dy` are offsets from the screen centre in pixels, `w`/`h` the box size) and run it again.
4. Set `sens` (and `m_yaw` if you changed it) in `config.json` to your in-game values. `nulls: true` matches your null-bind config.
5. Run `python sourcestrafe_overlay.py`. **F8** shows or hides the overlay, **F10** quits.

The overlay can't tell whether you're on a ramp or in the air, so read the turn meter during air time between ramps. Below `min_speed` (250 u/s) it stays quiet.
