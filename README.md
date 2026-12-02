# Self-driving 2D car

A red car in a pygame window that follows a dark oval line by itself, using the same **sense → think → act** loop as a real self-driving car.

Made for *Assignment 1: Make a Car Drive Itself*.

## Run it

Needs Python 3.11+ and pygame-ce.

```bash
python -m venv .venv
.venv/bin/pip install pygame-ce
.venv/bin/python main.py
```

## Keys

| Key | Action |
|---|---|
| Left / Right arrows | Steer |
| Up / Down arrows | Speed +0.5 / −0.5 |
| A | Autopilot on / off |
| B | Switch brain: bang-bang / smooth |
| 1–5 | Choose KP: 0.01 / 0.03 / 0.05 / 0.08 / 0.15 |
| R | Reset the car to the start |
| Esc | Quit |

## Demo videos

- [Bang-bang autopilot, 3 laps](media/full_3_rounds_bang_bang.webm): Step 9, steering is only full left, straight or full right
- [Smooth steering](media/smooth_steering_wheel.webm): Step 10 Challenge A, proportional control (`steer = KP * error`)

## Progress

- [x] Step 6: starter code runs
- [x] Step 7: drive with the keyboard
- [x] Step 8: sensors
- [x] Step 9: autopilot
- [x] Step 10: measure and improve
  - [x] Wobble meter
  - [x] Challenge A: smooth steering (proportional control)
  - [x] Challenge B: stops safely when the line is lost
  - [x] Challenge D: lap timer

## Results

**Bang-bang vs smooth at speed 4 (3 laps):**

| Brain | Frames off line | Wobble |
|---|---|---|
| Bang-bang | 0 | 0.610 |
| Smooth, KP = 0.05 | 0 | 0.195 |

The smooth brain is about 3 times smoother. Wobble = average jump of the steering per frame (0 to 2, lower is smoother).

**Tuning KP (3 laps each):**

| KP | Speed 5: frames off line | Speed 5: wobble | Speed 8: frames off line | Speed 8: wobble |
|---|---|---|---|---|
| 0.01 | 774 | 0.008 | 886 | 0.007 |
| 0.03 | 0 | 0.105 | 121 | 0.045 |
| **0.05** | **0** | **0.213** | **0** | **0.190** |
| 0.08 | 0 | 0.358 | 0 | 0.300 |
| 0.15 | 0 | 0.444 | 0 | 0.407 |

Chosen: **KP = 0.05**, the smallest value with 0 frames off line at both speeds and lower wobble than larger values. Small KP is too lazy to follow the bends; KP 0.1 and above gives full steer for every error, so it behaves like bang-bang. Full explanation in `week1-research-notes.md`, Step 10.

## Files

- `main.py`: the game and the car's loop
- `week1-research-notes.md`: Week 1 research (loop, sensors, SAE levels, crash analysis)
- `docs/`: NTSB crash report HAR-17/02 and its Russian translation
- `diagrams/`: pictures used in the notes
- `media/`: demo videos
