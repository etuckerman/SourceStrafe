# Changelog

Versions before this repository existed. Only the last of these was kept as a file, so the first commit contains all of them.

1. Bhop trainer: Source air-strafe physics in an endless corridor, A↔D gap timing, timeline, analysis panel, copyable report.
2. Nulls option, booster start speeds, actuation recommendation button.
3. Mouse-turn detection and key press vs mouse turn timing. The config button targets zero dead air at the 99th percentile.
4. Runs pooled per actuation (needs 100+ switches). Mouse turn measured from when the mouse stops to when it starts the other way.
5. Strafe-angle gauge, turn-speed meter, per-tick gain row on the timeline, angle histogram and stats.
6. Database storage and "Send run to Claude" raw input recording.
7. Surf map: start platform, 12 descending surf ramps alternating left and right, ramp collision, death floor. Recordings include position and map layout.

## In this repository

- Surf map: ramps in a straight line (all centred), still descending. Bigger, growing gaps between them (1280 to 2048 units) so every transfer needs a flick and an air strafe. Ramps are taller (1152) and drop further (896) so the bigger gaps can still be made from about 1500 u/s.
- Surf map: much bigger gaps (3584 growing to 5120 units) with taller ramps (1536), longer ramps (4096) and a 2048-unit drop between ramps. Leaving a ramp at about 2500 u/s or more makes the gaps.
- Surf map: low-speed course that stays under about 2000 u/s. Five ramps: a long first ramp that brings you to about 1300 u/s, then 384-unit drops. Gaps of 1792 to 2560 units are sized for about 1.35 s of air time per transfer.
- Surf map: height-capped low-speed course. The total drop from the platform to the lowest ramp bottom is 2240 units, so height alone can't take you past about 1900 u/s. Gaps of 1152 to 1600 units give about 1.0 to 1.3 s of air time.
- Overlay for CS:S: OCR speed reading, Raw Input mouse and keys, a click-through window with a turn-speed meter, desync warning, switch and key-vs-turn timing, and a rolling 15 s summary. It doesn't read the game process.
- Overlay: the turn meter is now the full angle gauge, worked out from mouse input and speed (at 150 aa, this tick's angle = 1 - turn this tick / window), with per-tick efficiency.
