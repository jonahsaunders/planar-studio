"""Boot to idle, then leave the USB MicroPython console available."""
import pa300

pa300.idle()
print("PA300 logic fixture ready. Outputs low. USB logic tests only.")
