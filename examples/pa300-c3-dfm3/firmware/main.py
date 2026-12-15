"""Start low, then flash D9 once to show that main.py reached idle."""
import pa300

pa300.idle()
pa300.blink()
print("PA300 C3 DFM3A HOLD. USB logic tests only. D9 on GP25.")
