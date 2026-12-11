import math
import random
import queue
import threading
import time

from luma.core.interface.serial import i2c
from luma.oled.device import ssd1306
from PIL import Image, ImageDraw

import config


W, H = 128, 64
IDLE_BEHAVIOUR_DELAY = (30, 60)
SLEEPY_IDLE_DELAY = 180
SLEEPY_DROOP_DURATION = 20
YAWN_DURATION = 1.1
DOUBLE_BLINK_DELAY = 0.22
WINK_DURATION = 0.8
EYE_ROLL_DURATION = 1.8
MOOD_DECAY_INTERVAL = 10 * 60
MOOD_STEP = 0.15
THINKING_GAZE_INTERVAL = 1.0
THINKING_GAZE_POSITIONS = ((8, -8), (-8, -8))
THINKING_SQUINT_SIDE = 1
THINKING_SQUINT_SCALE = 0.72

EXPR = {
    'neutral': dict(w=30, h=34, r=10, lid=0, gap=18),
    'happy': dict(w=32, h=22, r=11, lid=0, gap=18),
    'sad': dict(w=28, h=30, r=10, lid=-8, gap=20),
    'angry': dict(w=32, h=26, r=6, lid=9, gap=16),
    'surprised': dict(w=34, h=42, r=16, lid=0, gap=16),
    'confused': dict(w=28, h=30, r=10, lid=-4, gap=20),
    'sleepy': dict(w=32, h=10, r=5, lid=0, gap=18),
    'asleep': dict(w=32, h=2, r=1, lid=0, gap=18),
    'love': dict(w=32, h=30, r=14, lid=0, gap=18),
}


class Face:
    def __init__(self, initial_expression='neutral'):
        self.dev = ssd1306(i2c(port=1, address=getattr(config, 'OLED_ADDR', 0x3C)))
        expression = EXPR.get(initial_expression, EXPR['neutral'])
        self.cur = dict(expression, ox=0, oy=0)
        self.target = dict(self.cur)
        self.state = 'sleeping' if initial_expression == 'asleep' else 'idle'
        self.blink = 0.0
        self.next_blink = time.time() + 3
        self.next_look = time.monotonic() + 2
        self.idle_since = time.monotonic() if self.state == 'idle' else None
        self.next_bored_action = (
            self.idle_since + random.uniform(*IDLE_BEHAVIOUR_DELAY)
            if self.idle_since is not None
            else None
        )
        self.idle_action = None
        self.idle_action_started = None
        self.idle_action_until = None
        self.wink_side = None
        self.wink_amount = 0.0
        self.gesture_ox = 0.0
        self.gesture_oy = 0.0
        self.next_double_blink = None
        self.droop_progress = 0.0
        self.next_thinking_gaze = None
        self.thinking_gaze_index = 0
        self.squint_side = None
        self.mood = 0.0
        self.next_mood_decay = (
            self.idle_since + MOOD_DECAY_INTERVAL
            if self.idle_since is not None
            else None
        )
        self.speaking = False
        self.level = 0.0
        self.updates = queue.SimpleQueue()
        self.lock = threading.Lock()
        self.stop_event = threading.Event()
        self.thread = threading.Thread(target=self._loop, daemon=True)
        self.thread.start()

    def stop(self):
        self.stop_event.set()
        self.thread.join()

    def emote(self, name):
        with self.lock:
            self.target.update(EXPR.get(name, EXPR['neutral']))

    def look(self, ox, oy):
        with self.lock:
            self.target['ox'], self.target['oy'] = ox, oy

    def set_state(self, state):
        self.updates.put(('state', state))

    def set_audio_level(self, level):
        self.updates.put(('level', max(0.0, min(1.0, level))))

    def _set_state(self, state):
        waking_from_sleepy = self.state == 'idle' and self.droop_progress >= 1.0
        self.state = state
        self.speaking = state == 'speaking'
        if not self.speaking:
            self.level = 0.0
        if state == 'idle':
            self._start_idle_period()
            self.emote('neutral')
            self.look(0, 0)
        else:
            self.idle_since = None
            self.next_bored_action = None
            self.idle_action = None
            self.idle_action_started = None
            self.idle_action_until = None
            self.wink_side = None
            self.wink_amount = 0.0
            self.gesture_ox = 0.0
            self.gesture_oy = 0.0
            self.next_double_blink = None
            self.droop_progress = 0.0
            self.next_mood_decay = None
            self.next_thinking_gaze = None
            self.squint_side = None
        if state == 'listening':
            self.emote('surprised')
            self.look(0, 0)
            self.next_look = time.monotonic() + random.uniform(3, 6)
            if waking_from_sleepy:
                self.blink = 0.0
        elif state == 'thinking':
            self.emote('neutral')
            self.thinking_gaze_index = 0
            self.look(*THINKING_GAZE_POSITIONS[self.thinking_gaze_index])
            self.next_thinking_gaze = (
                time.monotonic() + THINKING_GAZE_INTERVAL
            )
            self.squint_side = THINKING_SQUINT_SIDE
        elif state == 'speaking':
            self.emote('neutral')
            self.look(0, 0)
        elif state == 'error':
            self.emote('confused')
            self.look(0, 0)
        elif state == 'follow_up':
            self.emote('neutral')
            self.look(0, 0)
            self.next_look = time.monotonic() + random.uniform(3, 6)

    def _start_idle_period(self):
        self.idle_since = time.monotonic()
        self.next_bored_action = self.idle_since + random.uniform(
            *IDLE_BEHAVIOUR_DELAY
        )
        self.idle_action = None
        self.idle_action_started = None
        self.idle_action_until = None
        self.wink_side = None
        self.wink_amount = 0.0
        self.gesture_ox = 0.0
        self.gesture_oy = 0.0
        self.next_double_blink = None
        self.droop_progress = 0.0
        self.next_mood_decay = self.idle_since + MOOD_DECAY_INTERVAL
        self.next_thinking_gaze = None
        self.squint_side = None

    def adjust_mood(self, amount):
        with self.lock:
            self.mood = max(-1.0, min(1.0, self.mood + amount))

    def wake_animation(self):
        self.state = 'waking'
        time.sleep(0.3)
        self.emote('sleepy')
        time.sleep(0.2)
        self.emote('surprised')
        time.sleep(0.25)
        self.emote('happy')
        time.sleep(0.2)
        self.set_state('idle')

    def sleep_animation(self):
        self.state = 'sleeping'
        self.look(0, 6)
        time.sleep(0.25)
        self.emote('sleepy')
        time.sleep(0.3)
        self.emote('asleep')
        self.look(0, 0)
        time.sleep(0.25)

    def _step(self):
        for key, value in self.target.items():
            self.cur[key] += (value - self.cur[key]) * 0.35

    def _idle_life(self):
        wall_now = time.time()
        idle_now = time.monotonic()
        if wall_now >= self.next_blink:
            self.blink = 1.0
            self.next_blink = wall_now + random.uniform(2.5, 6)
        if self.state == 'idle' and idle_now >= self.next_look:
            self.look(random.randint(-8, 8), random.randint(-4, 4))
            self.next_look = idle_now + random.uniform(1.5, 4)
        if self.state in ('listening', 'follow_up') and idle_now >= self.next_look:
            self.look(random.randint(-3, 3), random.randint(-2, 2))
            self.next_look = idle_now + random.uniform(4, 8)
        if (
            self.state == 'thinking'
            and self.next_thinking_gaze is not None
            and idle_now >= self.next_thinking_gaze
        ):
            self.thinking_gaze_index = (
                self.thinking_gaze_index + 1
            ) % len(THINKING_GAZE_POSITIONS)
            self.look(*THINKING_GAZE_POSITIONS[self.thinking_gaze_index])
            self.next_thinking_gaze = idle_now + THINKING_GAZE_INTERVAL
        if self.state == 'idle':
            self._update_idle_behaviour(idle_now)
        if (
            self.state == 'idle'
            and self.next_double_blink is not None
            and idle_now >= self.next_double_blink
        ):
            self.blink = 1.0
            self.next_double_blink = None
        if self.idle_action is not None and self.idle_action_until is not None:
            if idle_now >= self.idle_action_until:
                if self.idle_action == 'yawn':
                    self.emote('neutral')
                self.idle_action = None
                self.idle_action_started = None
                self.idle_action_until = None
                self.wink_side = None
                self.wink_amount = 0.0
                self.gesture_ox = 0.0
                self.gesture_oy = 0.0
            elif self.idle_action in ('wink', 'roll'):
                progress = (idle_now - self.idle_action_started) / (
                    self.idle_action_until - self.idle_action_started
                )
                envelope = math.sin(math.pi * progress)
                if self.idle_action == 'wink':
                    self.wink_amount = envelope
                else:
                    self.gesture_ox = 5 * envelope * math.sin(2 * math.pi * progress)
                    self.gesture_oy = -3 * envelope
        self.blink = max(0.0, self.blink - 0.18)

    def _update_idle_behaviour(self, now):
        idle_duration = now - self.idle_since
        while self.next_mood_decay is not None and now >= self.next_mood_decay:
            self.adjust_mood(-MOOD_STEP)
            self.next_mood_decay += MOOD_DECAY_INTERVAL

        if idle_duration >= SLEEPY_IDLE_DELAY:
            self.next_bored_action = None
            progress = min(
                1.0,
                (idle_duration - SLEEPY_IDLE_DELAY) / SLEEPY_DROOP_DURATION,
            )
            if progress > self.droop_progress:
                self.droop_progress = progress
                neutral = EXPR['neutral']
                sleepy = EXPR['sleepy']
                with self.lock:
                    for key in ('w', 'h', 'r'):
                        self.target[key] = neutral[key] + (
                            sleepy[key] - neutral[key]
                        ) * progress
            return

        if self.next_bored_action is None or now < self.next_bored_action:
            return

        self.next_bored_action = now + random.uniform(*IDLE_BEHAVIOUR_DELAY)
        with self.lock:
            mood = self.mood
        action = random.choices(
            ('look', 'yawn', 'double_blink', 'wink', 'roll'),
            weights=(1.0, 1.0 - 0.6 * mood, 1.0 + 0.6 * mood, 0.6, 0.4),
        )[0]
        if action == 'look':
            self.look(random.randint(-8, 8), random.randint(-4, 4))
        elif action == 'yawn':
            self.emote('sleepy')
            self.idle_action = 'yawn'
            self.idle_action_until = now + YAWN_DURATION
        elif action == 'double_blink':
            self.blink = 1.0
            self.next_double_blink = now + DOUBLE_BLINK_DELAY
        else:
            self.idle_action = action
            self.idle_action_started = now
            self.idle_action_until = now + (
                WINK_DURATION if action == 'wink' else EYE_ROLL_DURATION
            )
            if action == 'wink':
                self.wink_side = random.choice((-1, 1))

    def _draw(self):
        img = Image.new('1', (W, H))
        draw = ImageDraw.Draw(img)
        current = self.cur
        height = current['h'] * (1 - 0.9 * self.blink)
        if self.speaking:
            height += self.level * 6
        width, gap = current['w'], current['gap']
        center_y = H / 2 + current['oy'] + self.gesture_oy
        for side in (-1, 1):
            eye_height = height * (
                THINKING_SQUINT_SCALE if side == self.squint_side else 1
            )
            if side == self.wink_side:
                eye_height *= 1 - 0.9 * self.wink_amount
            center_x = W / 2 + current['ox'] + self.gesture_ox + side * (width / 2 + gap / 2)
            x0, x1 = center_x - width / 2, center_x + width / 2
            y0 = center_y - eye_height / 2
            draw.rounded_rectangle(
                (x0, y0, x1, center_y + eye_height / 2),
                radius=max(1, current['r']),
                fill=1,
            )
            if abs(current['lid']) > 1:
                inner_x = center_x - side * width / 2
                outer_x = center_x + side * width / 2
                low_x = inner_x if current['lid'] > 0 else outer_x
                draw.polygon(
                    [
                        (x0, y0 - 1),
                        (x1, y0 - 1),
                        (low_x, y0 + abs(current['lid']) * 1.5),
                    ],
                    fill=0,
                )
        self.dev.display(img)

    def _loop(self):
        while not self.stop_event.is_set():
            for _ in range(64):
                try:
                    kind, value = self.updates.get_nowait()
                except queue.Empty:
                    break
                if kind == 'state':
                    self._set_state(value)
                elif kind == 'level' and self.speaking:
                    self.level = value
            with self.lock:
                self._step()
            self._idle_life()
            self._draw()
            self.level *= 0.8
            self.stop_event.wait(0.05)
