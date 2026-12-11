import board
from kmk.kmk_keyboard import KMKKeyboard
from kmk.keys import KC
from kmk.scanners import DiodeOrientation
from kmk.modules.layers import Layers

# Must be imported BEFORE the keymap so the KC.LED_* keys exist.
from ledfx import LedFX

keyboard = KMKKeyboard()
keyboard.modules.append(Layers())
keyboard.extensions.append(LedFX())

keyboard.col_pins = (
    board.GP5, board.GP6, board.GP7, board.GP8, board.GP9, board.GP10, board.GP11,
    board.GP12, board.GP13, board.GP14, board.GP15, board.GP16, board.GP17, board.GP18,
)
keyboard.row_pins = (board.GP0, board.GP1, board.GP2, board.GP3, board.GP4)
keyboard.diode_orientation = DiodeOrientation.COL2ROW

_______ = KC.TRNS
XXXXXXX = KC.NO

keyboard.keymap = [
    # Layer 0
    [
        KC.ESC,  KC.N1, KC.N2, KC.N3, KC.N4, KC.N5, KC.N6, KC.N7, KC.N8, KC.N9, KC.N0,   KC.MINS, KC.EQL,  KC.BSPC,
        KC.TAB,  KC.Q,  KC.W,  KC.E,  KC.R,  KC.T,  KC.Y,  KC.U,  KC.I,  KC.O,  KC.P,    KC.LBRC, KC.RBRC, KC.BSLS,
        KC.CAPS, KC.A,  KC.S,  KC.D,  KC.F,  KC.G,  KC.H,  KC.J,  KC.K,  KC.L,  KC.SCLN, KC.QUOT, XXXXXXX, KC.ENT,
        KC.LSFT, KC.Z,  KC.X,  KC.C,  KC.V,  KC.B,  KC.N,  KC.M,  KC.COMM, KC.DOT, KC.SLSH, KC.RSFT, KC.UP, KC.DEL,
        KC.LCTL, KC.LGUI, KC.LALT, XXXXXXX, XXXXXXX, XXXXXXX, KC.SPC, XXXXXXX, XXXXXXX, KC.RALT, KC.MO(1), KC.LEFT, KC.DOWN, KC.RGHT,
    ],
    # Layer 1 (FN): F-keys + LED controls
    [
        KC.GRV,  KC.F1, KC.F2, KC.F3, KC.F4, KC.F5, KC.F6, KC.F7, KC.F8, KC.F9, KC.F10, KC.F11, KC.F12, _______,
        # Q..]  = effects 0-11
        _______, KC.LED_FX0, KC.LED_FX1, KC.LED_FX2, KC.LED_FX3, KC.LED_FX4, KC.LED_FX5, KC.LED_FX6, KC.LED_FX7, KC.LED_FX8, KC.LED_FX9, KC.LED_FX10, KC.LED_FX11, _______,
        # A = Bloom, S = LEDs on/off, D = Audio Visualizer
        _______, KC.LED_FX12, KC.LED_TOG, KC.LED_FX13, _______, _______, _______, _______, _______, _______, _______, _______, XXXXXXX, _______,
        # Z = prev effect, X = next effect, UP = brighter
        _______, KC.LED_PREV, KC.LED_NEXT, _______, _______, _______, _______, _______, _______, _______, _______, _______, KC.LED_BRI_UP, _______,
        # LEFT/RIGHT = speed (or colour in Solid), DOWN = dimmer
        _______, _______, _______, XXXXXXX, XXXXXXX, XXXXXXX, _______, XXXXXXX, XXXXXXX, _______, _______, KC.LED_SPD_DN, KC.LED_BRI_DN, KC.LED_SPD_UP,
    ],
]

if __name__ == '__main__':
    keyboard.go()
