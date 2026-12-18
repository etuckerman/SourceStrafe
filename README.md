# SourceStrafe

A browser trainer for Source-engine air strafing and surfing, tuned for KSF settings (66.67 tick, 150 airaccelerate, CS:S ground physics). Open `index.html` in a browser, click Play and strafe.

## Trainer (`index.html`)

- Source movement: ground friction and acceleration, air acceleration with the 30 u/s cap, gravity, autobhop, and surf-ramp collision. Ramps steeper than 45.6° can't be stood on, so you slide along them.
- Maps: descending surf ramps with a start platform, or a straight bhop corridor.
- Optional nulls (newest of A/D wins) to match an in-game null-bind config.
- Booster start speeds from 0 to 3500 u/s.
- Live HUD: strafe-angle gauge (crosshair vs velocity inside the gain window), turn-speed meter, A/D/jump/ground/gain timeline.
- Analysis panel: A↔D switch gaps, key press vs mouse turn timing, angle distribution, per-hop table and an actuation helper.
- "Send run to Claude" uploads the raw recording (every key event, every mouse event, per-tick state) for offline analysis.

## Analysis (`analysis/`)

Python replay of recorded runs. It reproduces the trainer's physics tick for tick (validated to within 0.07 u/s), then reruns each recording with changes to measure what they're worth:

- `load.py`: parse an exported run
- `sim.py`: replay engine, bhop corridor
- `sim2.py`: replay engine, corridor and surf ramps, starting from any recorded tick
- `validate.py`: check that the replay matches the recording
- `a1.py` to `a4.py`, `cmp.py`, `cmp4.py`: speed timeline, where speed is lost, strafe-phase profile, and replays with shifted key timing or scaled sensitivity
- `clean.py`: detect and remove ghost double-taps from a keyboard config
- `surftest.py`: sanity check for ramp collision

Run data isn't committed.

## Overlay (`overlay/`)

An external practice overlay for CS:S. It reads your speed from the screen and your own raw mouse and keyboard input, and shows turn speed vs optimal, sync and switch timing under your crosshair. It doesn't touch the game process. See `overlay/README.md`.
