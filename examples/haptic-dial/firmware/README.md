# Run the dial

Use the **Generic G431CBTx** target for the STM32G431CBT6 on revisions B and B2. The CH340N provides serial data. Program through J3 using a separate SWD probe.

1. Install the STMicroelectronics STM32 core for Arduino, STM32CubeProgrammer and SimpleFOC 2.4.0. Choose Generic STM32G4 series, Generic G431CBTx, serial enabled, USB CDC disabled and STM32CubeProgrammer SWD. The [generic board files](https://github.com/stm32duino/Arduino_Core_STM32/tree/main/variants/STM32G4xx/G431C%286-8-B%29T_G441CBT) select the internal oscillator. The board uses PA2/PA3 for serial and PA15/PB7 for I²C1.
2. Follow [first power](../ASSEMBLY.md#first-power) with the phase links open. Build [HapticDial.ino](HapticDial/HapticDial.ino), flash it through J3 and verify the serial IDLE message. A target build and physical test are outstanding. The [three-PWM driver](https://docs.simplefoc.com/bldcdriver3pwm) uses PA10, PA8, PA9 in winding order and PB12 for standby. A falling edge on PB11 latches a fault until a new alignment.
3. Install Python 3 and pyserial. Replace the device name with your CH340N port, such as COM5 on Windows. Check for one clean wrap through 0 to 6.28 radians per revolution. The read command never requests torque.

```sh
python3 -m pip install pyserial
python3 dial.py /dev/ttyUSB0 read
```

4. Follow [first power](../ASSEMBLY.md#first-power). With the knob free, enable a short trial. Each armed run aligns the rotor, moves the field by 90 electrical degrees and back, then checks mechanical travel and direction. The knob should move roughly 11.25° during the direction test. It can also move while finding its starting position. An alignment failure disables drive. Check drag, supply, magnetic field and wiring before retrying.

```sh
python3 dial.py /dev/ttyUSB0 wheel --arm --drag light
```

5. Press Ctrl+C to stop the host. Keep the physical power cutoff in reach. Select another mode by restarting the command. For desktop input install `pynput` and explicitly add `--keys`. This sends events to the focused desktop. A supported graphical session and OS input permissions are required.

| Mode | Feel | Optional host action |
|---|---|---|
| volume | 100 detents per turn | Volume up and down |
| edit | 24 detents per turn with a stronger periodic marker | Left and right arrows. Use --marker 2 for two turns between markers or 0 to disable them |
| spring | Spring and damper around the starting angle | Serial angle |
| wheel | Physical inertia with light or heavy damping | Scroll wheel |
| timer | One reverse revolution over 60 seconds with following-error cutoff | Serial progress |
| lock | 40 positions with deeper detents at 7, 19 and 32 | Serial position |

Edit markers are periodic. The host has no integration with an editor's scene metadata. The timer and spring apply active torque. This is an experimental controller with no safety-rated force limit. Stop after a short trial to inspect the hardware.

## Protocol and checks

The serial link uses 115200 baud. Send `?` to sample the angle while idle, `a` to align, then one of `v e s w t l`. Send `.` at least every 0.75 seconds to retain drive and `x` to disable. The host sends heartbeats every 0.15 seconds. The sketch stops after 90 seconds per run. It also stops on a driver fault, invalid magnet status, a failed read, an excessive sample gap, a large angle jump or excessive measured speed. These software checks depend on the MCU and bus continuing to run. Reports give mode, signed tick count, radians and rad/s.

Run `sh check.sh` with a C++17 compiler and Python 3 to test the control law, angle wrap, fault handling and simulated sketch. The host-test headers stay outside the Arduino sketch folder.
