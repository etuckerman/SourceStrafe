# SourceStrafe overlay (CS:S, Windows)

A practice overlay that sits under your crosshair and shows:

- **Angle gauge**: the same gauge as the browser trainer. The green band is the gain window and the centre line is the optimal angle. The marker goes orange to the right when you're turning too slowly (no gain) and red to the left when you're turning too fast (losing speed). It also shows your gain efficiency for the current tick. **DESYNC** means your mouse is turning against your strafe key.
- **Switch timing**: each A↔D switch in ms (+ is dead air, − is overlap).
- **Key vs turn**: when your new key went down compared with your mouse changing direction (− early, + late, 0 means inside the turn).
- **Last 15 s**: sync %, median turn speed, dead-air %, median key/turn offset.

## How it works (and what it doesn't do)

- Your speed is read with Windows' built-in OCR from a small box of the screen around your speedometer. This is plain screen capture, the same thing recording software does.
- Your mouse and keys are read with Windows Raw Input. It only listens and has no hooks.
- The overlay is a separate, click-through, always-on-top window.
- It **never** opens, reads or writes the CS:S process, never injects a DLL and never sends any input.

That avoids everything VAC is known to look for. Nobody outside Valve can guarantee what VAC does, though, so use it at your own risk. Also check whether KSF's rules allow on-screen strafe aids during timed or record runs. A VAC ban isn't the only thing you could lose.

Your direction of travel isn't on screen, but at 150 aa it doesn't need to be. Every tick that gains speed leaves your velocity exactly on the edge of the gain window, so the next tick's angle depends only on how far your mouse turned in that tick (your mouse counts × sens × m_yaw) and your speed. Checked against a recorded run, the angle predicted from the mouse alone matched the real angle on the median tick and gave the same verdict 93% of the time. It's wrong mainly on the first tick after landing and after a tick with no gain.

## Setup

1. Install Python 3.10+ for Windows, then run: `pip install -r requirements.txt`
2. Run CS:S in **windowed or borderless windowed** mode (launch options `-windowed -noborder`). Fullscreen hides the overlay and blocks the capture.
3. Run `python sourcestrafe_overlay.py --calibrate` once. It creates `config.json` and writes `speed_region.png` / `speed_region_ocr.png` every second. Check that your speed number is inside the box and that the console prints the right number. If it doesn't, edit `speed_region` in `config.json` (`dx`/`dy` are offsets from the screen centre in pixels, `w`/`h` the box size) and run it again.
4. Set `sens` (and `m_yaw` if you changed it) in `config.json` to your in-game values. `nulls: true` matches your null-bind config.
5. Run `python sourcestrafe_overlay.py`. **F8** shows or hides the overlay, **F10** quits.

The overlay can't tell whether you're on a ramp or in the air, so read the turn meter during air time between ramps. Below `min_speed` (250 u/s) it stays quiet.

## Practising offline (-insecure)

Launching CS:S with `-insecure` turns VAC off for that session (you can't join VAC-secured servers until you restart without it), so it's the safest place to use the overlay. A local server doesn't match KSF until you set it up. In the console:

```
sv_cheats 1
sv_airaccelerate 150
sv_maxvelocity 3500
cl_showpos 1
```

There's no KSF speedometer on a local server. `cl_showpos 1` shows your speed in the top-right as `vel: …`, and the overlay recognises that line. Point `speed_region` at it: `dx` and `dy` are offsets from the screen centre, so on 1920×1080 the top-right corner is around `dx: 840, dy: -500`. Run `--calibrate` and adjust until the console prints your speed. Note that `vel` may include vertical speed, which reads higher than your horizontal speed while you're falling or on a ramp. That makes the gauge's window slightly too narrow in those moments.

### Speedometer at the bottom of the screen

Many servers show speed in the hint text at the bottom centre (for example `Speed: 1234` or `1234 u/s`, often next to a timer). The overlay looks for the number next to `u/s`, `Speed` or `vel` first, so a timer in the same box won't be read as your speed. On 1920×1080 the bottom centre is around `"dx": 0, "dy": 440`. Keep the box tight around the speed line and run `--calibrate` to check.
