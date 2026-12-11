# ledfx.py - LED effects engine for the KMK keyboard (CircuitPython)
# Put this file in the root of CIRCUITPY, next to code.py.
#
# Effects (FN + key):
#   Q Rainbow Wave   W Solid Color   E Color Cycle   R Breathing
#   T Plasma         Y Aurora        U Fire          I Twinkle
#   O Comet          P Ripple        [ Ripple Dark   ] Rain Ripples
#   A Bloom (tap a key: it + neighbours glow and fade very slowly)
#   D Audio Visualizer (needs audio_bridge.py running on the PC; see that file)
#   S LEDs on/off    Z previous effect    X next effect
# FN + Up/Down    brightness
# FN + Left/Right speed (Solid Color: changes the colour; Audio Visualizer: changes the style)

import math
import random
import time

import board
import neopixel

from kmk.extensions import Extension
from kmk.keys import make_key

try:
    import microcontroller
    _NVM = microcontroller.nvm
except Exception:
    _NVM = None

try:
    import usb_cdc
except Exception:
    usb_cdc = None

# ------------------------------------------------------------------ config
LED_PIN = board.GP19
NUM_LEDS = 77
NUM_COLS = 14
FPS = 30

# Temporal dithering: smooths fades at low brightness (the LEDs only have
# 256 levels, so slow fades step visibly without it). Set False to disable.
DITHER = False
DITHER_BELOW = 24      # only dither channels dimmer than this (above it, steps are invisible
                       # and dithering would just add shimmer)

# Rough power limiter so the board never asks USB for more than it can give.
# If the limiter feels too strict (or too loose), tune these two numbers.
MA_BUDGET = 450
MA_PER_CHANNEL = 8.0

BRIGHTNESS_LEVELS = (0.03, 0.06, 0.10, 0.16, 0.24, 0.34, 0.46, 0.60)
SPEED_LEVELS = (0.25, 0.40, 0.60, 0.80, 1.00, 1.30, 1.70, 2.20, 3.00, 4.00)
SOLID_STEPS = 33          # 32 hues + white

# effect ids (order = FN+key order above)
FX_RAINBOW = 0
FX_SOLID = 1
FX_CYCLE = 2
FX_BREATH = 3
FX_PLASMA = 4
FX_AURORA = 5
FX_FIRE = 6
FX_TWINKLE = 7
FX_COMET = 8
FX_RIPPLE = 9
FX_RIPPLE_DARK = 10
FX_RAIN = 11
FX_BLOOM = 12
FX_AUDIO = 13
NUM_FX = 14

NUM_AUDIO_BANDS = 14      # one band per key column
NUM_VSTYLES = 4           # visualizer colour styles

# ------------------------------------------------------------ LED layout
# Chain order: data enters bottom-right, every row runs right-to-left up to
# ESC, then the 13 glow LEDs wrap the outside.
# (matrix row, columns that have a key, listed right-to-left)
CHAIN = [
    (4, (13, 12, 11, 10, 9, 6, 2, 1, 0)),
    (3, tuple(range(13, -1, -1))),
    (2, (13, 11, 10, 9, 8, 7, 6, 5, 4, 3, 2, 1, 0)),
    (1, tuple(range(13, -1, -1))),
    (0, tuple(range(13, -1, -1))),
]

POS = []            # (x, y) of every LED in key units
KEY_TO_LED = {}     # key_number -> LED index
LED_AT = {}         # (row, col) -> LED index
for _row, _cols in CHAIN:
    for _col in _cols:
        KEY_TO_LED[_row * NUM_COLS + _col] = len(POS)
        LED_AT[(_row, _col)] = len(POS)
        POS.append((float(_col), float(_row)))


def _glow_positions(n):
    # down the left side, along the bottom (left to right), up the right side
    out = []
    for i in range(n):
        d = (i + 0.5) * 27.0 / n
        if d < 6:
            out.append((-1.0, -1.0 + d))
        elif d < 21:
            out.append((-1.0 + (d - 6), 5.0))
        else:
            out.append((14.0, 5.0 - (d - 21)))
    return out


_NUM_KEY_LEDS = len(POS)
POS.extend(_glow_positions(NUM_LEDS - len(POS)))
GLOW_LEDS = list(range(_NUM_KEY_LEDS, NUM_LEDS))

# per column: LED indices from the bottom key up (columns have 4 or 5 keys)
COL_LEDS = []
for _c in range(NUM_COLS):
    COL_LEDS.append([LED_AT[(_r, _c)] for _r in (4, 3, 2, 1, 0) if (_r, _c) in LED_AT])

_CLASSIC_HUE = (85, 70, 48, 22, 0)        # green -> yellow -> red, bottom to top
_NEON_HUE = (128, 148, 170, 200, 230)     # cyan -> blue -> magenta

# neighbours (within ~1.9 key units) for the Bloom effect
NEI = []
for _i in range(NUM_LEDS):
    _xi, _yi = POS[_i]
    _lst = []
    for _j in range(NUM_LEDS):
        if _j == _i:
            continue
        _dx = POS[_j][0] - _xi
        _dy = POS[_j][1] - _yi
        _d2 = _dx * _dx + _dy * _dy
        if _d2 <= 3.7:
            _lst.append((_j, math.sqrt(_d2)))
    NEI.append(_lst)


def _wheel(p):
    p &= 255
    if p < 85:
        return (255 - p * 3, p * 3, 0)
    if p < 170:
        p -= 85
        return (0, 255 - p * 3, p * 3)
    p -= 170
    return (p * 3, 0, 255 - p * 3)


PALETTE = [_wheel(i) for i in range(256)]

# ------------------------------------------------------- custom KMK keys
_FX = None
_REPEATABLE = ('bri+', 'bri-', 'spd+', 'spd-')


def _register(name, action):
    def _press(key, keyboard, *args, **kwargs):
        if _FX is not None:
            _FX.do(action)
        return keyboard

    def _release(key, keyboard, *args, **kwargs):
        if _FX is not None:
            _FX.stop_repeat(action)
        return keyboard

    make_key(names=(name,), on_press=_press, on_release=_release)


for _n, _a in (
    ('LED_BRI_UP', 'bri+'),
    ('LED_BRI_DN', 'bri-'),
    ('LED_SPD_UP', 'spd+'),
    ('LED_SPD_DN', 'spd-'),
    ('LED_TOG', 'toggle'),
    ('LED_NEXT', 'next'),
    ('LED_PREV', 'prev'),
):
    _register(_n, _a)
for _k in range(NUM_FX):
    _register('LED_FX%d' % _k, 'fx%d' % _k)


# ------------------------------------------------------------- the engine
class LedFX(Extension):
    def __init__(self, default_fx=FX_RAINBOW):
        super().__init__()
        global _FX
        _FX = self

        self.fx = default_fx
        self.bri = 3
        self.spd = 4
        self.solid = 0
        self.on = True

        self.pixels = None
        self.buf = [0.0] * (NUM_LEDS * 3)
        self.err = [random.random() for _ in range(NUM_LEDS * 3)]   # dither residue
        self.phase = 0.0
        self.frame = 1.0 / FPS
        self._last = 0.0
        self._blank = False
        self._rep = None
        self._dirty = 0.0
        self._saved = None

        # per-effect state
        self.ripples = []
        self.heat = [0.0] * NUM_LEDS     # bloom brightness
        self.rate = [0.0] * NUM_LEDS     # bloom decay per second
        self.bhue = [0] * NUM_LEDS       # bloom colour
        self.tw = [0.0] * NUM_LEDS       # twinkle brightness
        self.thue = [0] * NUM_LEDS       # twinkle colour
        self.flame = [0.0] * NUM_LEDS    # fire heat
        self._next_rain = 0.0

        # audio visualizer state
        self.vstyle = 0
        self.atarget = [0] * NUM_AUDIO_BANDS      # latest bands from the PC (0..250)
        self.lvl = [0.0] * NUM_AUDIO_BANDS        # smoothed bar heights (0..1)
        self.pk = [0.0] * NUM_AUDIO_BANDS         # peak markers (in rows)
        self.phold = [0.0] * NUM_AUDIO_BANDS
        self._abuf = b''
        self._audio_t = -10.0
        self._ser = None

        self.effects = (
            ('Rainbow Wave', self.fx_rainbow),
            ('Solid Color', self.fx_solid),
            ('Color Cycle', self.fx_cycle),
            ('Breathing', self.fx_breathing),
            ('Plasma', self.fx_plasma),
            ('Aurora', self.fx_aurora),
            ('Fire', self.fx_fire),
            ('Twinkle', self.fx_twinkle),
            ('Comet', self.fx_comet),
            ('Ripple', self.fx_ripple),
            ('Ripple Dark', self.fx_ripple_dark),
            ('Rain Ripples', self.fx_rain),
            ('Bloom', self.fx_bloom),
            ('Audio Visualizer', self.fx_audio),
        )
        self._load()

    # ---- KMK hooks (all of them must exist) ----
    def on_runtime_enable(self, sandbox):
        return

    def on_runtime_disable(self, sandbox):
        return

    def during_bootup(self, sandbox):
        if usb_cdc is not None and usb_cdc.data is not None:
            self._ser = usb_cdc.data
            self._ser.timeout = 0
            self._ser.write_timeout = 0
        self.pixels = neopixel.NeoPixel(
            LED_PIN, NUM_LEDS, brightness=1.0,
            auto_write=False, pixel_order=neopixel.GRB,
        )
        # startup sweep along the chain
        s = BRIGHTNESS_LEVELS[self.bri]
        for i in range(NUM_LEDS):
            c = PALETTE[(i * 256) // NUM_LEDS]
            self.pixels[i] = (int(c[0] * s), int(c[1] * s), int(c[2] * s))
            self.pixels.show()
            time.sleep(0.008)

    def before_matrix_scan(self, sandbox):
        now = time.monotonic()
        if now - self._last < self.frame:
            return
        self._tick(now)

    def after_matrix_scan(self, sandbox):
        ev = getattr(sandbox, 'matrix_update', None)
        if ev is not None and getattr(ev, 'pressed', False):
            self._on_press(ev.key_number, time.monotonic())

    def before_hid_send(self, sandbox):
        return

    def after_hid_send(self, sandbox):
        return

    def on_powersave_enable(self, sandbox):
        return

    def on_powersave_disable(self, sandbox):
        return

    # ---- user actions (from the FN keys) ----
    def do(self, action, repeat=False):
        now = time.monotonic()
        if action == 'bri+':
            if self.bri < len(BRIGHTNESS_LEVELS) - 1:
                self.bri += 1
        elif action == 'bri-':
            if self.bri > 0:
                self.bri -= 1
        elif action == 'spd+':
            if self.fx == FX_SOLID:
                self.solid = (self.solid + 1) % SOLID_STEPS
            elif self.fx == FX_AUDIO:
                self.vstyle = (self.vstyle + 1) % NUM_VSTYLES
            elif self.spd < len(SPEED_LEVELS) - 1:
                self.spd += 1
        elif action == 'spd-':
            if self.fx == FX_SOLID:
                self.solid = (self.solid - 1) % SOLID_STEPS
            elif self.fx == FX_AUDIO:
                self.vstyle = (self.vstyle - 1) % NUM_VSTYLES
            elif self.spd > 0:
                self.spd -= 1
        elif action == 'toggle':
            self.on = not self.on
            self._blank = False
        elif action == 'next':
            self._set_fx((self.fx + 1) % NUM_FX)
        elif action == 'prev':
            self._set_fx((self.fx - 1) % NUM_FX)
        elif action.startswith('fx'):
            self._set_fx(int(action[2:]))
        self._dirty = now
        if not repeat and action in _REPEATABLE:
            self._rep = [action, now + 0.45]

    def stop_repeat(self, action):
        if self._rep is not None and self._rep[0] == action:
            self._rep = None

    def _set_fx(self, n):
        self.fx = n
        self.on = True
        self._blank = False
        self.ripples = []
        self.heat = [0.0] * NUM_LEDS
        self.tw = [0.0] * NUM_LEDS
        self._next_rain = 0.0
        print('LED fx:', self.effects[n][0])

    # ---- saved settings (survive unplugging) ----
    def _load(self):
        if _NVM is None:
            return
        try:
            if _NVM[0] == 0xA7 and _NVM[1] == 1:
                fx, bri, spd, solid, on = _NVM[2], _NVM[3], _NVM[4], _NVM[5], _NVM[6]
                if (fx < NUM_FX and bri < len(BRIGHTNESS_LEVELS)
                        and spd < len(SPEED_LEVELS) and solid < SOLID_STEPS):
                    self.fx, self.bri, self.spd, self.solid = fx, bri, spd, solid
                    self.on = bool(on)
                    if _NVM[7] < NUM_VSTYLES:
                        self.vstyle = _NVM[7]
            self._saved = (self.fx, self.bri, self.spd, self.solid, self.on, self.vstyle)
        except Exception:
            pass

    def _save(self):
        if _NVM is None:
            return
        cur = (self.fx, self.bri, self.spd, self.solid, self.on, self.vstyle)
        if cur == self._saved:
            return
        try:
            _NVM[0:8] = bytes((0xA7, 1, self.fx, self.bri, self.spd,
                               self.solid, 1 if self.on else 0, self.vstyle))
            self._saved = cur
        except Exception:
            pass

    # ---- frame loop ----
    def _on_press(self, key_number, now):
        led = KEY_TO_LED.get(key_number)
        if led is None or not self.on:
            return
        fx = self.fx
        if fx == FX_RIPPLE or fx == FX_RIPPLE_DARK or fx == FX_RAIN:
            self._spawn_ripple(led, now, False)
        elif fx == FX_BLOOM:
            self._bloom_hit(led, now)

    def _tick(self, now):
        dt = now - self._last
        if dt > 0.25:
            dt = 0.25
        self._last = now

        if self._rep is not None and now >= self._rep[1]:
            self.do(self._rep[0], True)
            self._rep[1] = now + 0.12

        if self._dirty and now - self._dirty > 3.0:
            self._save()
            self._dirty = 0.0

        if self._ser is not None:
            self._audio_poll(now)

        if not self.on:
            if not self._blank:
                self.pixels.fill((0, 0, 0))
                self.pixels.show()
                self._blank = True
            return

        sp = SPEED_LEVELS[self.spd]
        self.phase += dt * sp
        self.effects[self.fx][1](now, dt, sp)
        self._flush()

    def _flush(self):
        buf = self.buf
        fx = self.fx
        # only the ripple effects stack colours past 255, so only they need a clamp
        if fx == FX_RIPPLE or fx == FX_RIPPLE_DARK or fx == FX_RAIN:
            for k in range(NUM_LEDS * 3):
                if buf[k] > 255.0:
                    buf[k] = 255.0
        scale = BRIGHTNESS_LEVELS[self.bri]
        ma = sum(buf) * scale * MA_PER_CHANNEL / 255.0
        if ma > MA_BUDGET:
            scale *= MA_BUDGET / ma
        px = self.pixels
        j = 0
        if DITHER and fx != FX_SOLID:
            err = self.err
            lim = DITHER_BELOW
            for i in range(NUM_LEDS):
                r = buf[j] * scale
                g = buf[j + 1] * scale
                b = buf[j + 2] * scale
                if r < lim:
                    r += err[j]
                    ri = int(r)
                    err[j] = r - ri
                else:
                    ri = int(r)
                if g < lim:
                    g += err[j + 1]
                    gi = int(g)
                    err[j + 1] = g - gi
                else:
                    gi = int(g)
                if b < lim:
                    b += err[j + 2]
                    bi = int(b)
                    err[j + 2] = b - bi
                else:
                    bi = int(b)
                px[i] = (ri, gi, bi)
                j += 3
        else:
            for i in range(NUM_LEDS):
                px[i] = (int(buf[j] * scale), int(buf[j + 1] * scale), int(buf[j + 2] * scale))
                j += 3
        px.show()

    # ---- helpers ----
    def _clear(self):
        self.buf = [0.0] * (NUM_LEDS * 3)

    def _fill_rainbow(self, scale):
        buf = self.buf
        ph = self.phase * 40.0
        j = 0
        for x, y in POS:
            c = PALETTE[int(x * 12.0 + y * 5.0 - ph) & 255]
            buf[j] = c[0] * scale
            buf[j + 1] = c[1] * scale
            buf[j + 2] = c[2] * scale
            j += 3

    def _spawn_ripple(self, led, now, rain):
        ox, oy = POS[led]
        dists = [math.sqrt((x - ox) ** 2 + (y - oy) ** 2) for x, y in POS]
        if rain:
            hue = random.randrange(256)
        else:
            hue = (int(ox * 12) + int(now * 20) + 128) & 255
        if len(self.ripples) >= 6:
            self.ripples.pop(0)
        self.ripples.append([now, dists, PALETTE[hue], rain])

    def _draw_ripples(self, now, sp):
        buf = self.buf
        alive = []
        for rp in self.ripples:
            rain = rp[3]
            if rain:
                life, speed, w = 2.2, 6.0, 2.0
            else:
                life, speed, w = 1.2, 12.0, 1.5
            a = (now - rp[0]) * sp
            if a >= life:
                continue
            alive.append(rp)
            u = a / life
            fade = 4.0 * u * (1.0 - u) if rain else (1.0 - u)
            radius = a * speed
            dists = rp[1]
            cr, cg, cb = rp[2]
            for i in range(NUM_LEDS):
                d = dists[i] - radius
                if d < 0:
                    d = -d
                if d < w:
                    k = (1.0 - d / w) * fade
                    j = i * 3
                    buf[j] += cr * k
                    buf[j + 1] += cg * k
                    buf[j + 2] += cb * k
        self.ripples = alive

    def _bloom_hit(self, led, now):
        hue = (int(now * 20) + int(POS[led][0] * 12)) & 255
        heat = self.heat
        rate = self.rate
        bhue = self.bhue
        heat[led] = 1.0
        rate[led] = 1.0 / 14.0          # the pressed key fades the slowest (~14s)
        bhue[led] = hue
        for j, d in NEI[led]:
            lvl = 0.6 / (d * math.sqrt(d))   # dimmer than the key, dimmer further out
            if lvl >= heat[j]:
                heat[j] = lvl
                rate[j] = 1.0 / 10.0    # surroundings fade out first (~4-6s)
                bhue[j] = hue

    # ---- effects: each one fills self.buf (0..255 floats, r g b per LED) ----
    def fx_rainbow(self, now, dt, sp):
        self._fill_rainbow(1.0)

    def fx_solid(self, now, dt, sp):
        if self.solid >= SOLID_STEPS - 1:
            c = (255, 255, 240)
        else:
            c = PALETTE[(self.solid * 8) & 255]
        self.buf = [c[0], c[1], c[2]] * NUM_LEDS

    def fx_cycle(self, now, dt, sp):
        c = PALETTE[int(self.phase * 25.0) & 255]
        self.buf = [c[0], c[1], c[2]] * NUM_LEDS

    def fx_breathing(self, now, dt, sp):
        c = PALETTE[int(self.phase * 6.0) & 255]
        k = (math.sin(self.phase * 2.2 - 1.57) + 1.0) * 0.5
        k = k * k
        self.buf = [c[0] * k, c[1] * k, c[2] * k] * NUM_LEDS

    def fx_plasma(self, now, dt, sp):
        p = self.phase
        buf = self.buf
        j = 0
        for x, y in POS:
            v = (math.sin(x * 0.55 + p * 1.3)
                 + math.sin(y * 1.1 - p * 0.9)
                 + math.sin((x + y) * 0.45 + p * 0.7))
            c = PALETTE[int((v + 3.0) * 42.0 + p * 12.0) & 255]
            buf[j] = c[0]
            buf[j + 1] = c[1]
            buf[j + 2] = c[2]
            j += 3

    def fx_aurora(self, now, dt, sp):
        p = self.phase
        buf = self.buf
        j = 0
        for x, y in POS:
            h = 115.0 + 55.0 * math.sin(x * 0.4 + p * 0.7) + 20.0 * math.sin(y * 0.9 - p * 0.5)
            v = 0.5 + 0.5 * math.sin(x * 0.65 - p * 1.0 + y * 0.7)
            v = 0.12 + 0.88 * v * v
            c = PALETTE[int(h) & 255]
            buf[j] = c[0] * v
            buf[j + 1] = c[1] * v
            buf[j + 2] = c[2] * v
            j += 3

    def fx_fire(self, now, dt, sp):
        a = 0.35 * sp
        if a > 0.9:
            a = 0.9
        buf = self.buf
        fl = self.flame
        j = 0
        for i in range(NUM_LEDS):
            yy = (POS[i][1] + 1.0) / 6.0          # 0 at top, 1 at bottom
            target = random.random() * (0.25 + 0.9 * yy)
            if target > 1.0:
                target = 1.0
            h = fl[i] + (target - fl[i]) * a
            fl[i] = h
            r = h * 2.2
            g = (h - 0.35) * 1.8
            b = (h - 0.8) * 4.0
            buf[j] = 255.0 if r > 1.0 else r * 255.0
            buf[j + 1] = 0.0 if g < 0 else (255.0 if g > 1.0 else g * 255.0)
            buf[j + 2] = 0.0 if b < 0 else (255.0 if b > 1.0 else b * 255.0)
            j += 3

    def fx_twinkle(self, now, dt, sp):
        tw = self.tw
        thue = self.thue
        p = 14.0 * sp * dt
        n = int(p)
        if random.random() < p - n:
            n += 1
        for _ in range(n):
            i = random.randrange(NUM_LEDS)
            tw[i] = 1.0
            thue[i] = random.randrange(256)
        fall = dt * 0.8 * sp
        buf = self.buf
        j = 0
        for i in range(NUM_LEDS):
            v = tw[i]
            if v > 0.0:
                c = PALETTE[thue[i]]
                k = v * v
                buf[j] = c[0] * k
                buf[j + 1] = c[1] * k
                buf[j + 2] = c[2] * k
                v -= fall
                tw[i] = v if v > 0.0 else 0.0
            else:
                buf[j] = 0.0
                buf[j + 1] = 0.0
                buf[j + 2] = 0.0
            j += 3

    def fx_comet(self, now, dt, sp):
        u = (self.phase * 0.3) % 2.0
        if u < 1.0:
            head = -2.0 + 17.0 * u
            d = 1.0
        else:
            head = -2.0 + 17.0 * (2.0 - u)
            d = -1.0
        c = PALETTE[int(self.phase * 8.0) & 255]
        buf = self.buf
        j = 0
        for x, y in POS:
            behind = (head - x) * d
            if behind < 0.0:
                k = 1.0 + behind / 0.9
                if k < 0.0:
                    k = 0.0
            else:
                k = 1.0 - behind / 6.0
                if k < 0.0:
                    k = 0.0
                k = k * k
            buf[j] = c[0] * k
            buf[j + 1] = c[1] * k
            buf[j + 2] = c[2] * k
            j += 3

    def fx_ripple(self, now, dt, sp):
        self._fill_rainbow(0.22)
        self._draw_ripples(now, sp)

    def fx_ripple_dark(self, now, dt, sp):
        self._clear()
        self._draw_ripples(now, sp)

    def fx_rain(self, now, dt, sp):
        self._clear()
        if now >= self._next_rain:
            self._spawn_ripple(random.randrange(NUM_LEDS), now, True)
            self._next_rain = now + (0.35 + random.random() * 0.9) / sp
        self._draw_ripples(now, sp)

    def fx_bloom(self, now, dt, sp):
        heat = self.heat
        rate = self.rate
        bhue = self.bhue
        buf = self.buf
        j = 0
        for i in range(NUM_LEDS):
            h = heat[i]
            if h > 0.0:
                c = PALETTE[bhue[i]]
                k = h * h
                buf[j] = c[0] * k
                buf[j + 1] = c[1] * k
                buf[j + 2] = c[2] * k
                h -= rate[i] * dt * sp
                heat[i] = h if h > 0.0 else 0.0
            else:
                buf[j] = 0.0
                buf[j + 1] = 0.0
                buf[j + 2] = 0.0
            j += 3

    # ---- audio visualizer ----
    def _audio_poll(self, now):
        ser = self._ser
        n = ser.in_waiting
        if not n:
            return
        data = ser.read(n)
        if not data:
            return
        if 254 in data:                 # the PC script's "who are you?" ping
            ser.write(b'LEDFX\n')
        buf = (self._abuf + data)[-90:]
        # newest complete frame = last 0xFF byte with 14 band bytes after it
        i = len(buf) - (NUM_AUDIO_BANDS + 1)
        while i >= 0:
            if buf[i] == 255:
                for c in range(NUM_AUDIO_BANDS):
                    self.atarget[c] = buf[i + 1 + c]
                self._audio_t = now
                buf = buf[i + NUM_AUDIO_BANDS + 1:]
                break
            i -= 1
        self._abuf = buf

    def _vis_color(self, style, c, k, n):
        if style == 0:
            return PALETTE[_CLASSIC_HUE[(k * 4) // (n - 1)]]
        if style == 1:
            return PALETTE[(c * 18) & 255]
        if style == 2:
            return PALETTE[_NEON_HUE[(k * 4) // (n - 1)]]
        return PALETTE[(int(self.phase * 25.0) + c * 10 + k * 10) & 255]

    def fx_audio(self, now, dt, sp):
        self._clear()
        buf = self.buf
        if now - self._audio_t > 1.5:
            # no audio from the PC: dim blue pulse on the bottom keys = "waiting"
            k = 0.08 + 0.14 * (math.sin(now * 2.0) + 1.0) * 0.5
            for c in range(NUM_AUDIO_BANDS):
                buf[COL_LEDS[c][0] * 3 + 2] = 255.0 * k
            for c in range(NUM_AUDIO_BANDS):
                self.lvl[c] = 0.0
                self.pk[c] = 0.0
            return

        att = dt * 25.0
        if att > 1.0:
            att = 1.0
        fall = dt * 1.6
        style = self.vstyle
        lvl = self.lvl
        for c in range(NUM_AUDIO_BANDS):
            t = self.atarget[c] / 250.0
            cur = lvl[c]
            if t > cur:
                cur += (t - cur) * att          # fast attack
            else:
                cur -= fall                     # slower release
                if cur < t:
                    cur = t
            lvl[c] = cur
            col = COL_LEDS[c]
            n = len(col)
            h = cur * n

            # peak marker: holds a moment, then drops
            pk = self.pk[c]
            if h >= pk:
                pk = h
                self.phold[c] = 0.4
            elif self.phold[c] > 0.0:
                self.phold[c] -= dt
            else:
                pk -= dt * 3.0
                if pk < 0.0:
                    pk = 0.0
            self.pk[c] = pk

            for k in range(n):
                f = h - k
                if f <= 0.0:
                    break
                if f > 1.0:
                    f = 1.0
                cc = self._vis_color(style, c, k, n)
                j = col[k] * 3
                buf[j] = cc[0] * f
                buf[j + 1] = cc[1] * f
                buf[j + 2] = cc[2] * f

            if pk >= 1.0 and pk > h + 0.5:
                pi = int(pk)
                if pi >= n:
                    pi = n - 1
                j = col[pi] * 3
                buf[j] = 230.0
                buf[j + 1] = 230.0
                buf[j + 2] = 230.0

        # glow ring pulses with the bass
        bass = (lvl[0] + lvl[1] + lvl[2]) / 3.0
        if style == 0:
            gc = PALETTE[int((1.0 - bass) * 85.0) & 255]
        elif style == 2:
            gc = PALETTE[int(128.0 + bass * 100.0) & 255]
        else:
            gc = PALETTE[(int(self.phase * 20.0) + 128) & 255]
        gk = 0.04 + bass * bass
        for led in GLOW_LEDS:
            j = led * 3
            buf[j] = gc[0] * gk
            buf[j + 1] = gc[1] * gk
            buf[j + 2] = gc[2] * gk
