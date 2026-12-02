"""Assignment 1: Make a Car Drive Itself - starter code.

Run it with:   python main.py
Keys:  Left/Right arrows = steer   Up/Down = speed +/- 0.5
       A = autopilot on/off   B = bang-bang / smooth brain   1-5 = KP
       R = reset   Esc = quit
"""
import math
import pygame

# ---------------- Settings ----------------
WIDTH, HEIGHT = 900, 600
BG_COLOR = (235, 235, 225)    # light floor
LINE_COLOR = (40, 40, 40)     # dark line the car must follow
CAR_COLOR = (220, 60, 50)
SENSOR_COLOR = (0, 120, 255)
FPS = 60                      # loop runs 60 times per second
TURN_RATE = 4.0               # degrees the car turns per frame at full steer
START = (450, 115, 0)         # x, y, heading (degrees, 0 = pointing right)

# Step 8: sensors.
# Each sensor is a point in front of the car. Its angle is measured FROM the car's heading:
#   -40 = 40 degrees to the LEFT of where the car points, +40 = 40 degrees to the RIGHT.
# Step 10, Challenge A: 5 sensors instead of 2 (Step 9 used [-30, 30]).
# With 5 sensors the car can tell "a little off" (only -20 sees the line)
# from "a lot off" (only -40 sees the line).
#
#            -20   0   +20
#        -40     \ | /     +40         <- 5 points in a fan in front of the car
#                 car
SENSOR_ANGLES = [-40, -20, 0, 20, 40]   # degrees from the heading: negative = left, positive = right
SENSOR_DISTANCE = 25          # pixels ahead of the car's centre

# Challenge A: the "gain" of the smooth brain = how strongly the car reacts to the error.
# steer = KP * error. The error is in degrees (from -40 to +40), so:
#   KP = 0.01 -> error 40 gives steer 0.4  (soft, lazy turns)
#   KP = 0.03 -> error 40 gives steer 1.2 -> clamped to 1.0 by Car.move()
#   KP = 0.15 -> error 10 already gives steer 1.5 -> full turn (almost like bang-bang)
KP = 0.05
# Keys 1..5 pick one of these KP values while the game runs (for the KP table).
KP_CHOICES = [0.01, 0.03, 0.05, 0.08, 0.15]

# Challenge B: fail safely. If NO sensor sees the line for this many frames IN A ROW,
# the autopilot gives up and stops the car. 30 frames at 60 FPS = half a second.
LOST_LIMIT = 30
LOST_COLOR = (200, 0, 0)      # red text for the "LINE LOST: STOPPED" warning

# Challenge D: lap timer. The finish line is an imaginary vertical line through the start
# point (x = 450), but only on the TOP half of the oval, where the car starts.
FINISH_X = START[0]           # 450: the x of the start/finish line
FINISH_COLOR = (255, 200, 0)  # yellow stripe drawn on the screen (NOT on the track,
                              # so the sensors never see it: they read the track surface)


class Car:
    def __init__(self, x, y, heading):
        self.x = x
        self.y = y
        self.heading = heading    # degrees: 0 = right, 90 = down (screen y grows downward)
        self.speed = 2.0          # pixels per frame

    def move(self, steer):
        """steer: -1.0 = full left, 0.0 = straight, +1.0 = full right.

        This is the ACT step of the loop. It runs once every frame (60 times a second)
        and does two things: (1) turn a little, (2) move forward a little.
        """
        # Safety clamp: whatever the brain or keyboard sends, keep steer between -1 and +1.
        # min(1.0, steer) cuts off anything above +1, max(-1.0, ...) cuts off anything below -1.
        # Example: steer = 3.0 -> min(1.0, 3.0) = 1.0 -> max(-1.0, 1.0) = 1.0
        steer = max(-1.0, min(1.0, steer))

        # 1. TURN.
        # TURN_RATE = 4.0 degrees per frame at full steer.
        #   steer = +1.0 -> heading grows by 4 degrees  -> car turns right (clockwise)
        #   steer = -1.0 -> heading shrinks by 4 degrees -> car turns left
        #   steer =  0.0 -> heading does not change      -> car goes straight
        # Adding to the heading turns RIGHT because in pygame y grows downwards.
        self.heading += steer * TURN_RATE

        # 2. DEGREES -> RADIANS.
        # math.cos() and math.sin() only understand radians (a full circle = 2*pi, not 360).
        # math.radians(90) = 1.5708...
        rad = math.radians(self.heading)

        # 3. MOVE FORWARD in the direction the car now points.
        # cos(angle) = how much of one step goes sideways (x),
        # sin(angle) = how much of one step goes up/down (y).
        # Examples (one step, speed = 1):
        #   heading   0 deg (right): cos = 1,    sin = 0    -> x + 1, y stays
        #   heading  90 deg (down):  cos = 0,    sin = 1    -> x stays, y + 1
        #   heading 180 deg (left):  cos = -1,   sin = 0    -> x - 1, y stays
        #   heading  45 deg (diag.): cos = 0.71, sin = 0.71 -> a bit right AND a bit down
        # cos^2 + sin^2 = 1, so the step is always exactly 1 pixel long,
        # and multiplying by self.speed makes it `speed` pixels long.
        # (draw() uses the same cos/sin idea to find where the car's nose is.)
        self.x += math.cos(rad) * self.speed
        self.y += math.sin(rad) * self.speed

    def draw(self, screen):
        rad = math.radians(self.heading)
        nose = (self.x + math.cos(rad) * 14, self.y + math.sin(rad) * 14)
        left = (self.x + math.cos(rad + 2.5) * 10, self.y + math.sin(rad + 2.5) * 10)
        right = (self.x + math.cos(rad - 2.5) * 10, self.y + math.sin(rad - 2.5) * 10)
        pygame.draw.polygon(screen, CAR_COLOR, [nose, left, right])


def make_track():
    """Draw the track once on its own surface, so sensors can read it."""
    track = pygame.Surface((WIDTH, HEIGHT))
    track.fill(BG_COLOR)
    pygame.draw.ellipse(track, LINE_COLOR, (100, 100, 700, 400), 30)
    return track


# ---------------- SENSE ----------------
def sensor_points(car):
    """Return a list of (x, y) points just ahead of the car.

    It is the same cos/sin idea as Car.move(): "go N pixels in direction D".
    The only difference: the direction is the car's heading PLUS the sensor's angle.
    """
    points = []
    for angle in SENSOR_ANGLES:            # angle = -30 (left sensor), then +30 (right sensor)
        # Direction of this sensor = where the car points + the sensor's own angle.
        # Example: car heading 0 (right), left sensor -30 -> it looks 30 degrees up-right.
        rad = math.radians(car.heading + angle)
        # Start at the car's centre and go SENSOR_DISTANCE pixels in that direction.
        # cos -> how far in x, sin -> how far in y (exactly like in move()).
        sx = car.x + math.cos(rad) * SENSOR_DISTANCE
        sy = car.y + math.sin(rad) * SENSOR_DISTANCE
        points.append((sx, sy))
    # With 2 angles we return 2 points: [(left_x, left_y), (right_x, right_y)]
    return points


def read_sensors(car, track):
    """Return one True/False per sensor point: is it on the dark line?

    This is the SENSE step: for every sensor point, look at the colour of the TRACK
    under it. True = dark line, False = light floor.
    Result example: [True, False] = left sensor on the line, right sensor off it.
    """
    # List comprehension = a short for-loop that builds a list:
    # "for every (x, y) from sensor_points, put on_line(track, x, y) into the list".
    return [on_line(track, x, y) for (x, y) in sensor_points(car)]


# ---------------- THINK ----------------
# The brain's memory. It lives OUTSIDE the function, so its value survives from one
# frame to the next. (A normal variable inside brain() would be forgotten every frame.)
last_steer = 0.0


def brain(readings):
    """Turn the sensor readings into a steering value from -1.0 to +1.0.

    This is the THINK step. The rule: steer TOWARDS the sensor that sees the line.

        left   right   meaning                       steer
        True   True    centred on the line           0.0  (straight)
        True   False   line is to the LEFT           -1.0 (full left)
        False  True    line is to the RIGHT          +1.0 (full right)
        False  False   lost the line                 keep doing what we did last

    This is called "bang-bang" control: only full left, straight or full right.
    """
    # "global" tells Python: when I write last_steer = ... here, change the variable
    # ABOVE the function, do not create a new one that disappears after this frame.
    global last_steer

    # readings is a list like [True, False]. readings[0] = first (left) sensor,
    # readings[-1] = last (right) sensor. Using -1 keeps working even if we add a
    # middle sensor later: the last one is always the rightmost.
    left, right = readings[0], readings[-1]

    if left and right:
        # Both sensors are on the line: the car is centred. Go straight.
        last_steer = 0.0
    elif left and not right:
        # Only the LEFT sensor sees the line: the line is slipping away to the left.
        # Steer left (negative) to get back on top of it.
        last_steer = -1.0
    elif right and not left:
        # Only the RIGHT sensor sees the line: steer right (positive).
        last_steer = 1.0
    else:
        # Neither sensor sees the line: we lost it. We do not know where it is,
        # so we keep the last decision. If we were turning left when we lost it,
        # the line is probably still on the left, so turning left again brings us back.
        # (We do NOT change last_steer here, that is the whole trick.)
        pass

    return last_steer


def smooth_brain(readings):
    """Challenge A: PROPORTIONAL steering. Steer a little when the line is a little off,
    steer a lot when it is far off. (This is the "P" in PID control used by real robots.)

    readings = 5 True/False values, one per sensor, in the same order as SENSOR_ANGLES.

    Example walk-through (KP = 0.03):
        readings      = [False, True,  True, False, False]
        SENSOR_ANGLES = [ -40,   -20,    0,    20,    40 ]
        seen          = [-20, 0]                  (angles of the sensors that see the line)
        error         = (-20 + 0) / 2 = -10       (line is a bit to the LEFT)
        steer         = 0.03 * -10   = -0.30      (turn left gently, 30% of full steer)
    """
    # Same memory as brain(): we change the variable OUTSIDE the function.
    # Both brains share it, so switching brains with B does not cause a jump to 0.
    global last_steer

    # zip() walks over two lists side by side and makes pairs:
    #   zip([-40, -20, 0, 20, 40], [False, True, True, False, False])
    #   -> (-40, False), (-20, True), (0, True), (20, False), (40, False)
    # "if on" keeps only the pairs where the sensor sees the line, and we keep the angle.
    # Result: a list of the angles where the line is, e.g. [-20, 0].
    seen = [angle for angle, on in zip(SENSOR_ANGLES, readings) if on]

    # An empty list counts as False, so "not seen" = "no sensor sees the line".
    if not seen:
        # Lost the line: we do not know where it is, so keep the last decision
        # (same trick as bang-bang: we were turning towards it, keep turning).
        return last_steer

    # ERROR = where the line is, measured as an angle from where the car points.
    # It is the AVERAGE of the angles that see the line: sum / how many.
    #   negative -> line is to the LEFT      0 -> line is straight ahead
    #   positive -> line is to the RIGHT     the bigger the number, the further away
    # Examples:  [0] -> 0   [-20, 0] -> -10   [-40] -> -40   [0, 20, 40] -> 20
    error = sum(seen) / len(seen)

    # P-control: steering is PROPORTIONAL to the error (error twice as big -> steer twice as big).
    # The sign of the error is already the right direction:
    #   line on the left -> error negative -> steer negative -> turn left.
    last_steer = KP * error

    # Clamp to -1..+1 HERE, not only in Car.move(). A real steering wheel cannot turn
    # more than "full". Without this, KP = 0.5 and error = 40 gave steer = 20: the car
    # still turned only at full (move() clamps), but the wobble meter saw a "jump" of 20
    # and showed a wobble above 2, which is impossible for a wheel that goes from -1 to +1.
    #   min(1.0, 20)   -> 1.0     max(-1.0, 1.0) -> 1.0
    #   min(1.0, -0.3) -> -0.3    max(-1.0, -0.3) -> -0.3   (normal values do not change)
    last_steer = max(-1.0, min(1.0, last_steer))
    return last_steer


# ---------------- Manual driving ----------------
def keyboard_steer():
    keys = pygame.key.get_pressed()
    if keys[pygame.K_LEFT]:
        return -1.0
    if keys[pygame.K_RIGHT]:
        return 1.0
    return 0.0


def on_line(track, x, y):
    """True if the point (x, y) is inside the window and on the dark line."""
    if not (0 <= x < WIDTH and 0 <= y < HEIGHT):
        return False
    r, g, b, _ = track.get_at((int(x), int(y)))
    return r + g + b < 300


def main():
    # KP is a setting at the top of the file. "global" lets keys 1..5 change it here.
    global KP
    pygame.init()
    screen = pygame.display.set_mode((WIDTH, HEIGHT))
    pygame.display.set_caption("Self-driving 2D car")
    clock = pygame.time.Clock()
    font = pygame.font.SysFont(None, 26)
    big_font = pygame.font.SysFont(None, 56)   # Challenge B: bigger letters for the warning
    track = make_track()
    car = Car(*START)
    autopilot = True              # start on autopilot
    frames_off_line = 0
    # Step 10: wobble meter = how much the steering jumps. Lower = smoother.
    wobble = 0.0                  # sum of all steering jumps so far
    prev_steer = 0.0              # the steering value of the previous frame
    frames = 0                    # how many frames have passed
    new_run = False               # True = a key changed the settings: start measuring again
    steer = 0.0
    # Challenge A: which brain drives in autopilot. False = bang-bang (Step 9), True = smooth (P).
    # Starts with smooth, because that is the improved one. Press B to switch.
    use_smooth = True
    # Challenge B: safety stop.
    lost_frames = 0               # how many frames IN A ROW no sensor has seen the line
    line_lost = False             # True = the autopilot gave up and stopped the car
    # Challenge D: lap timer.
    # pygame.time.get_ticks() = milliseconds since pygame.init() (a stopwatch that never stops).
    # We remember WHEN the current lap started; lap time = now - lap_start.
    laps = 0                      # finished laps
    lap_start = pygame.time.get_ticks()
    last_lap = None               # seconds of the last finished lap (None = no lap yet)
    best_lap = None               # fastest lap so far

    running = True
    while running:
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                running = False
            elif event.type == pygame.KEYDOWN:
                if event.key == pygame.K_ESCAPE:
                    running = False
                # A and R: we check BOTH the letter (event.key) and the physical key
                # on the keyboard (event.scancode). With a Russian layout the R key
                # sends the letter "к", so event.key alone would not match K_r.
                # The scancode is the same whatever the layout is.
                elif event.key == pygame.K_a or event.scancode == pygame.KSCAN_A:
                    autopilot = not autopilot
                    # Challenge B: switching the autopilot on or off starts the safety
                    # check from zero. So after a stop you can press A, drive back to
                    # the line by hand (Up to give speed), and press A again.
                    lost_frames = 0
                    line_lost = False
                    new_run = True
                elif event.key == pygame.K_r or event.scancode == pygame.KSCAN_R:
                    car = Car(*START)
                    lost_frames = 0       # Challenge B: a reset also clears the stop
                    line_lost = False
                    laps = 0              # Challenge D: the timer starts again too
                    lap_start = pygame.time.get_ticks()
                    last_lap = None
                    best_lap = None
                    new_run = True        # Step 10: start the measurements again
                # Step 7: speed control.
                # KEYDOWN fires ONCE per key press (not every frame while held),
                # so one press of Up = exactly +0.5 speed.
                elif event.key == pygame.K_UP:
                    car.speed += 0.5             # gas: 0.5 pixels per frame faster
                    new_run = True
                elif event.key == pygame.K_DOWN:
                    # brake: 0.5 slower, but max(0, ...) never lets speed go below 0,
                    # so the car can stop but never drive backwards.
                    car.speed = max(0.0, car.speed - 0.5)
                    new_run = True
                # Challenge A: B switches the brain (bang-bang <-> smooth).
                # Scancode check again, so it works with the Russian layout too.
                elif event.key == pygame.K_b or event.scancode == pygame.KSCAN_B:
                    use_smooth = not use_smooth
                    new_run = True
                # Keys 1..5 choose KP from KP_CHOICES (1 = 0.01 ... 5 = 0.15).
                # K_1 .. K_5 are numbers that follow each other, so
                # event.key - pygame.K_1 gives 0 for "1", 1 for "2" ... 4 for "5":
                # exactly the position (index) in the KP_CHOICES list.
                elif pygame.K_1 <= event.key <= pygame.K_5:
                    KP = KP_CHOICES[event.key - pygame.K_1]
                    new_run = True

        # Step 10: NEW RUN = the settings changed (R, A, B, 1-5, Up, Down), so the old
        # numbers belong to a different experiment. Without this, the wobble shown was an
        # average over EVERYTHING since the last R: e.g. 1000 frames of smooth + 1000 frames
        # of bang-bang gave 0.426, which is neither brain's real wobble (0.172 and 0.666).
        # Also R puts the speed back to 2, so for speed 5 you press Up after R, and those
        # first frames at speed 2 used to be mixed into the result.
        # prev_steer is NOT reset: it is the real steering of the last frame.
        if new_run:
            wobble = 0.0
            frames = 0
            frames_off_line = 0
            new_run = False

        readings = read_sensors(car, track)                     # SENSE
        # THINK: in manual mode the keyboard decides; in autopilot one of the two brains.
        if not autopilot:
            steer = keyboard_steer()
        elif use_smooth:
            steer = smooth_brain(readings)    # Challenge A: proportional steering
        else:
            steer = brain(readings)           # Step 9: bang-bang

        # Challenge B: SAFETY CHECK, between THINK and ACT. It can overrule the brain.
        # Only in autopilot: when you drive by hand, YOU are the safety driver.
        if autopilot:
            # any(list) = True if AT LEAST ONE value in the list is True.
            #   any([False, True, False, False, False]) -> True  (someone sees the line)
            #   any([False, False, False, False, False]) -> False (nobody sees it)
            if any(readings):
                lost_frames = 0           # line seen: the count IN A ROW starts again
            else:
                lost_frames += 1          # one more frame without the line
            # Half a second without the line: the brain is now only guessing
            # (it repeats last_steer). A real car must not carry on blindly, so we stop.
            if lost_frames >= LOST_LIMIT:
                line_lost = True
            if line_lost:
                car.speed = 0.0           # stop the car
                steer = 0.0               # and stop turning: move() turns the heading even
                                          # at speed 0, so the car would spin on the spot

        prev_x = car.x                # Challenge D: where the car was BEFORE this step
        car.move(steer)                                          # ACT

        # Challenge D: did the car cross the finish line in this frame?
        # One frame moves the car only a few pixels, so it never lands exactly on x = 450.
        # Instead we check: BEFORE the step it was left of the line, AFTER it is on or past it.
        #   prev_x = 448.5, car.x = 452.5 -> 448.5 < 450 <= 452.5 -> crossed!
        #   prev_x = 452.5, car.x = 456.5 -> 452.5 < 450 is False   -> not crossed
        # "a < b <= c" in Python means "a < b and b <= c".
        # Left -> right only, so driving backwards over the line by hand does not count.
        # car.y < HEIGHT / 2: only the TOP part of the oval (the bottom part also has x = 450,
        # but there the car drives right -> left, and it is not our finish line).
        # The car STARTS at exactly x = 450, so the first step (450 -> 452) is not a crossing:
        # 450 < 450 is False. The first lap ends when it comes back round.
        if prev_x < FINISH_X <= car.x and car.y < HEIGHT / 2:
            now = pygame.time.get_ticks()
            last_lap = (now - lap_start) / 1000   # milliseconds -> seconds
            lap_start = now                       # the next lap starts right now
            laps += 1
            # best_lap is None before the first lap, so the first lap is always the best.
            if best_lap is None or last_lap < best_lap:
                best_lap = last_lap

        # Wobble meter: abs() removes the minus sign, so a jump to the left counts
        # the same as a jump to the right. Example: 0 -> -1 adds 1, 0.20 -> 0.25 adds 0.05.
        # Only count frames when the car MOVES. A stopped car (Challenge B, or speed 0)
        # has steer 0 every frame, and each of those frames added a jump of 0, which slowly
        # pulled the average down towards 0 and made a stopped car look "smooth".
        if car.speed > 0:
            wobble += abs(steer - prev_steer)   # how much the steering jumped this frame
            frames += 1
        prev_steer = steer                  # remember it for the next frame

        if not on_line(track, car.x, car.y):
            frames_off_line += 1

        screen.blit(track, (0, 0))
        # Challenge D: yellow finish stripe across the top of the oval (line y = 100..130).
        pygame.draw.line(screen, FINISH_COLOR, (FINISH_X, 95), (FINISH_X, 135), 3)
        car.draw(screen)
        for (sx, sy) in sensor_points(car):
            pygame.draw.circle(screen, SENSOR_COLOR, (int(sx), int(sy)), 4)
        mode = "MANUAL"
        if autopilot:
            # Show which brain drives, and KP for the smooth one (needed for the KP table).
            mode = f"AUTOPILOT smooth KP={KP}" if use_smooth else "AUTOPILOT bang-bang"
        # speed is shown too, so you can see Up/Down working (needed for the Step 7 experiments).
        text = f"{mode}   speed {car.speed:.1f}   steer {steer:+.2f}   frames off line: {frames_off_line}   wobble: {wobble / max(frames, 1):.3f}"
        # wobble / frames = average jump per frame. max(frames, 1) avoids dividing by 0.
        screen.blit(font.render(text, True, (20, 20, 20)), (12, 12))
        screen.blit(font.render("[Up/Down] speed   [A] autopilot   [B] brain   [1-5] KP   [R] reset   [Esc] quit", True, (90, 90, 90)), (12, 36))
        # Challenge D: lap counter. f"{x:.2f}" = 2 digits after the dot (12.3456 -> "12.35").
        # Before the first lap there is no time yet, so we show "-".
        current = (pygame.time.get_ticks() - lap_start) / 1000   # this lap so far
        last_text = f"{last_lap:.2f}s" if last_lap is not None else "-"
        best_text = f"{best_lap:.2f}s" if best_lap is not None else "-"
        lap_text = f"laps: {laps}   this lap: {current:.1f}s   last: {last_text}   best: {best_text}"
        screen.blit(font.render(lap_text, True, (20, 20, 20)), (12, 60))
        if line_lost:
            # Challenge B: a big red warning in the middle of the screen.
            # get_rect(center=...) places the text so that its CENTRE is at that point.
            warning = big_font.render("LINE LOST: STOPPED", True, LOST_COLOR)
            screen.blit(warning, warning.get_rect(center=(WIDTH // 2, HEIGHT // 2)))
            hint = font.render("press R to reset, or A to drive by hand", True, LOST_COLOR)
            screen.blit(hint, hint.get_rect(center=(WIDTH // 2, HEIGHT // 2 + 40)))
        pygame.display.flip()
        clock.tick(FPS)

    pygame.quit()


if __name__ == "__main__":
    main()
