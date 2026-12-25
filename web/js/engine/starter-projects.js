import { couponConfiguration } from './measurement-records.js';

export const starterProjects = [
  {
    kind: 'inductor', name: 'Square impedance coupon',
    target: 'Explore a single-layer coil near 0.88 µH.',
    edit: 'Change turns or track clearance and compare inductance, resistance, and self-resonance.',
    expected: 'The six-turn starting design predicts about 0.88 µH and 104 MHz self-resonance.',
    setup: defaults => couponConfiguration('A', defaults),
  },
  {
    kind: 'transformer', name: 'Two-layer air-core transformer',
    target: 'Make a 2:1 turns-ratio winding with six primary turns and three secondary turns.',
    edit: 'Open Windings and change secondary turns. Compare the turns ratio, coupling, and loaded voltage.',
    expected: 'The starting design reports a 2:1 turns ratio and coupling around 0.63.',
    setup: defaults => ({ ...defaults, primaryTurns: 6, secondaryTurns: 3 }),
  },
  {
    kind: 'motor', name: 'Three-phase rotary stator',
    target: 'Explore a balanced 12-coil, 16-pole PCB motor.',
    edit: 'Open Design tools → Rotor and change the driver peak current or DC bus voltage. Compare the operating limit.',
    expected: 'The starting winding estimates about 40 mN·m at 1.5 A peak, before applying continuous operating limits.',
    setup: defaults => ({ ...defaults, coilCount: 12, phases: 3, polePairs: 8 }),
  },
  {
    kind: 'filter', name: 'Three-resonator hairpin filter',
    target: 'Explore a 2.30–2.50 GHz target passband.',
    edit: 'Move a feed tap or widen a resonator gap. Compare the response with the prototype.',
    expected: 'The starting geometry predicts a centre near 2.40 GHz and about 3.3 dB insertion loss.',
    setup: defaults => ({ ...defaults, family: 'hairpin', order: 3, band: 'bandpass',
      f1: 2.3e9, f2: 2.5e9, rfStackSource: 'manual' }),
  },
  {
    kind: 'antenna', name: '13.56 MHz NFC loop',
    target: 'Tune a compact loop to 13.56 MHz.',
    edit: 'Change the loop diameter or turn count and note how the external tuning capacitance changes.',
    expected: 'The starting loop estimates about 671 nH and calls for about 200 pF of external tuning capacitance.',
    setup: defaults => ({ ...defaults, family: 'nfc', freq: 13.56e6 }),
  },
];

// Hardware examples have mechanical assemblies and KiCad projects under examples/.
// Keep its identity separate from the generic three-phase starter.
export const hardwareExamples = [{
  id: 'haptic-dial', kind: 'motor', name: 'Haptic Dial', folder: 'examples/haptic-dial',
  target: 'Explore a six-layer stator between two rings of 16 magnets.',
  views: [
    { title: 'Assembly', image: 'images/haptic-dial-hero.jpg', caption: 'The STM32G431 and motor driver share the six-layer PCB with the twelve coils.' },
    { title: 'Main PCB', image: 'images/haptic-dial-mount.jpg', caption: 'From left to right, the programming pads, 3.3 V supply, STM32, driver, USB-C port and encoder connection.' },
    { title: 'Routing', image: 'images/haptic-dial-routing.jpg', caption: 'The same controller area with components, front copper and back copper. All three views are from above.' },
    { title: 'Cutaway', image: 'images/haptic-dial-section.jpg', caption: 'The brass shaft joins the two rotors through the centre of the fixed PCB. The AS5600 reads its angle below.' },
    { title: 'Controller', image: 'images/haptic-dial-controller.jpg', caption: 'The STM32G431 at left drives the STSPIN233 at right. Three removable zero-ohm links connect the bridge to the coils.' },
  ],
  edit: 'Vary both air gaps or the peak phase current. Compare torque and copper loss.',
  expected: 'The model estimates torque. Open examples/haptic-dial in Backplane for the populated stator, encoder, mechanics and firmware.',
  setup: defaults => ({
    ...defaults, motorFamily: 'dual-rotor', dOuter: 60, dInner: 26,
    spanDeg: 26, coilCount: 12, phases: 3, polePairs: 8, layers: 6,
    turns: 5, traceW: 0.30, traceS: 0.30, viaDrill: 0.30, viaPad: 0.70,
    padDrill: 1, padSize: 2, terminalBreakout: 'phases', boardT: 1.6,
    magnetDiameter: 8, magnetThickness: 3, magnetBr: 1.42,
    topGap: 1.3, bottomGap: 1.3, current: 0.09, vdc: 5, rpm: 30,
    // JLC06161H-7628E, depths from the outside of the first copper foil.
    physicalStack: ['F.Cu', 'In1.Cu', 'In2.Cu', 'In3.Cu', 'In4.Cu', 'B.Cu'].map((name, i) => ({
      name, thicknessMm: i === 0 || i === 5 ? 0.035 : 0.0152,
      centerHeightMm: [0.0175, 0.253, 0.3682, 1.1662, 1.2814, 1.5169][i],
    })),
  }),
}];

hardwareExamples.unshift({
  ...hardwareExamples[0],
  id: 'haptic-dial-planar', name: 'Planar Haptic Dial', folder: 'examples/haptic-dial-planar',
  target: 'Inspect the motor winding of the single-board dial with inductive position feedback.',
  views: [
    { title: 'Assembly', image: 'images/dial-c-hero.jpg', caption: 'One six-layer PCB carries the motor, STM32, driver and inductive angle sensor.' },
    { title: 'Encoder', image: 'images/dial-c-encoder.jpg', caption: 'A six-turn exciter surrounds two receive windings. The curves show ideal projected area.' },
    { title: 'Target', image: 'images/dial-c-target.jpg', caption: 'The silver aluminium half-ring faces the stator. Blue marks the insulating PET counterweight.' },
    { title: 'Electronics', image: 'images/dial-c-mount.jpg', caption: 'U6 at the upper left sends four analog signals to the STM32. Choose the LDC5071 or LDC5072 assembly list.' },
    { title: 'Motor', image: 'images/dial-c-motor.jpg', caption: 'Exploded view of the two magnet carriers and the fixed stator. Only the upper carrier holds the encoder target.' },
  ],
  expected: 'Motor estimates exclude the sensor and new rotor inertia. See the example project for KiCad, mechanical files and calibration.',
});
