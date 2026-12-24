# Run the dial

The sketch targets **ST B-G431B-ESC1** with the ST-LINK daughterboard. Keep motor power disconnected during programming. The installed ST board must have J8 pull-ups to 3.3 V and the correct PB7/PB8 routing. See the [wiring checklist](../ASSEMBLY.md).

1. Install Arduino IDE, the STMicroelectronics STM32 board package with the B-G431B-ESC1 variant, STM32CubeProgrammer and Simple FOC 2.4.0. Select the B-G431B-ESC1 board under Discovery, ST-LINK SWD upload and the hardware serial port. Leave USB CDC disabled. The board variant connects Serial to the ST-LINK virtual COM port. See [ST's variant](https://github.com/stm32duino/Arduino_Core_STM32/blob/main/variants/STM32G4xx/G431C%286-8-B%29U_G441CBU/variant_B_G431B_ESC1.h) and [SimpleFOC's driver example](https://github.com/simplefoc/Arduino-FOC/tree/master/examples/hardware_specific_examples/B_G431B_ESC1).
2. Open [HapticDial.ino](HapticDial/HapticDial.ino), compile for that target and upload over ST-LINK. The sketch uses SimpleFOC's complementary PWM driver and implements its own voltage-mode commutation. The motor starts disabled. Host-side tests exercise the state machine with simulated peripherals. The STM32 build and physical drive still need testing.
3. Install Python 3 and pyserial. Replace the port below with the one for your ST-LINK. On Windows it may be COM5. The read command never requests torque. Turn by hand and check for one wrap between 0 and 6.28 radians, with no sensor errors. Check the [AS5600 datasheet](https://www.mouser.com/datasheet/2/588/AMS_AS5600_Datasheet_EN_v1-372293.pdf) for field diagnostics.

```sh
python3 -m pip install pyserial
python3 dial.py /dev/ttyACM0 read
```

4. Follow [first power](../ASSEMBLY.md#first-power). With the knob free, enable a short trial. Each armed run aligns the rotor, moves the field by 90 electrical degrees and back, then checks mechanical travel and direction. The knob should move roughly 11.25° during the direction test. It can also move while finding its starting position. An alignment failure disables drive. Check drag, supply, magnetic field and wiring before retrying.

```sh
python3 dial.py /dev/ttyACM0 wheel --arm --drag light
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

The serial link uses 115200 baud. Send `?` to sample the angle while idle, `a` to align, then one of `v e s w t l`. Send `.` at least every 0.75 seconds to retain drive and `x` to disable. The host sends heartbeats every 0.15 seconds. The sketch stops after 90 seconds per run. It also stops on invalid magnet status, a failed read, an excessive sample gap, a large angle jump or excessive measured speed. These software checks depend on the MCU and bus continuing to run. Reports give mode, signed tick count, radians and rad/s.

Run `sh check.sh` with a C++17 compiler and Python 3 to test the control law, angle wrap, fault handling and simulated sketch. The host-test headers stay outside the Arduino sketch folder.
