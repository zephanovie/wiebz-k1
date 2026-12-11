import board
import digitalio
import storage
import usb_cdc

# Second USB serial port ("data") that the PC audio script talks to.
# The normal console port stays on, so errors and prints still show up.
usb_cdc.enable(console=True, data=True)

# Esc = ROW1 (GP0) + COL1 (GP5) on your matrix
col = digitalio.DigitalInOut(board.GP5)
row = digitalio.DigitalInOut(board.GP0)
col.switch_to_output(value=True)
row.switch_to_input(pull=digitalio.Pull.DOWN)

# Esc NOT held -> hide the CIRCUITPY drive
if not row.value:
    storage.disable_usb_drive()

row.deinit()
col.deinit()
