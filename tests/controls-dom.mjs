/* Parameter boxes, the board parser and exported names, with a real DOM. */
import assert from 'node:assert/strict';
const { Window } = await import(process.env.PLANAR_DOM_MODULE || 'happy-dom');
const w = new Window({ url: 'http://localhost/' });
Object.assign(globalThis, { window: w, document: w.document });
const { Panel, withinLimits } = await import('../web/js/ui/controls.js');
const { driveFields, processFields, fmtHz } = await import('../web/js/ws/common.js');
const { artwork, pad, track, label } = await import('../web/js/engine/artwork.js');
const { parseBoard, checkPlacement } = await import('../web/js/engine/boardcheck.js');
const { exportKicadMod, exportKicadPcb } = await import('../web/js/engine/exporters.js');
const { sexpr } = await import('../web/js/engine/boardcheck.js');
const filter = await import('../web/js/ws/filter.js');

const state = { freq: 1e6, traceW: 0.35, viaDrill: 0.3, layers: 2 }, commits = [];
const panel = new Panel(document.createElement('div'), state, (key, value) => commits.push([key, value]));
panel.group({ key: 'g', title: 'g', fields: [...driveFields(), ...processFields(),
  { key: 'layers', type: 'range', label: 'Copper layers', min: 1, max: 16, step: 1 }] });
panel.sync();
const box = key => panel.fields.get(key).node.querySelector('input.val');
const press = (key, name, shiftKey = false) => box(key).dispatchEvent(new w.KeyboardEvent('keydown', { key: name, shiftKey }));
const type = (key, text) => { box(key).value = text; box(key).dispatchEvent(new w.Event('change')); };

assert.equal(box('freq').value, fmtHz(1e6));
press('freq', 'ArrowUp');
assert.equal(state.freq, 1001000, 'An arrow key steps the value behind "1.000M", not the text');
press('freq', 'ArrowDown', true);
assert.equal(state.freq, 991000);
box('freq').value = '13.56789M'; press('freq', 'Enter');
box('freq').dispatchEvent(new w.Event('change'));  // Browsers send this as the box loses focus.
assert.equal(state.freq, 13567890, 'Rounded text does not overwrite the value that was typed');
for (let i = 0; i < 7; i++) press('traceW', 'ArrowUp');
assert.equal(state.traceW, 0.385, 'Repeated steps do not accumulate rounding noise');
state.traceW = 0.03;
for (let i = 0; i < 9; i++) press('traceW', 'ArrowDown');
assert.equal(state.traceW, 0.02, 'Arrow keys stop at the same limit as typing');
type('viaDrill', '-1');
assert.ok(state.viaDrill > 0);
type('layers', '2.6'); assert.equal(state.layers, 3);
type('layers', '400'); assert.equal(state.layers, 16);
type('traceW', '3.5'); assert.equal(state.traceW, 3.5, 'Typing may exceed the slider');
type('traceW', '1000000'); assert.equal(state.traceW, 20);
const filterFields = [];
filter.rail({ state: filter.defaults(), fields: new Map(), group: g => { filterFields.push(...(g.fields || [])); return { append() {}, querySelector: () => null, dataset: {} }; } }, { config: filter.defaults });
assert.equal(withinLimits(0.02, filterFields.find(f => f.key === 'subEr')), 1, 'A dielectric constant stays physical');
assert.equal(withinLimits(-55, { min: -40, max: 125, step: 1, unit: '°C' }), -55);

// KiCad 9 and 10 write (fill yes). Copper inside a filled shape is still copper.
const board = body => `(kicad_pcb (version 20241229) (layers (0 "F.Cu" signal) (2 "B.Cu" signal)) (net 0 "") (net 1 "A") (net 2 "B") ${body})`;
const plate = fill => `(gr_poly (pts (xy -20 -20) (xy 20 -20) (xy 20 20) (xy -20 20)) (stroke (width 0.1) (type solid)) (fill ${fill}) (layer "F.Cu") (net 2) (uuid "p"))`;
const design = artwork();
design.tracks.push(track('F.Cu', 0.3, [[-2, 0], [2, 0]], { net: 'A' }));
const conflicts = body => checkPlacement(design, parseBoard(board(body)), { clearance: 0.2 }).findings.filter(f => f.type === 'copper').length;
for (const [fill, expected] of [['yes', 1], ['solid', 1], ['no', 0], ['none', 0]]) assert.equal(conflicts(plate(fill)), expected, `fill ${fill}`);

const footprint = pads => `(footprint "X" (layer "F.Cu") (at 0 8) (uuid "f") ${pads})`;
assert.equal(conflicts(footprint('(pad "1" smd custom (at 0 0) (size 1 1) (layers "F.Cu") (net 2 "B") (uuid "c"))')), 0);
assert.equal(conflicts(footprint('(pad "1" smd custom (at 0 0) (size 1 1) (layers "F.Cu") (net 2 "B") (primitives (gr_poly (pts (xy -1 0) (xy 1 0) (xy 0 -8)) (width 0) (fill yes))) (uuid "c"))')), 1,
  'A custom pad reaches as far as its primitives');
assert.equal(conflicts(footprint('(pad "1" thru_hole circle (at 0 0) (size 2 2) (drill 1 (offset 0 -7)) (layers "*.Cu") (net 2 "B") (uuid "o"))')), 1,
  'A drill offset moves the pad copper');
assert.ok(parseBoard(board('(gr_text "a\tb" (at 0 0) (layer "F.SilkS") (uuid "t"))')), 'A tab in board text is readable');

// Free-text names must not break the files they appear in.
const name = 'Loop 6" \\ "A"', named = artwork({ name });
named.tracks.push(track('F.Cu', 0.3, [[0, 0], [5, 0]], { net: name }));
named.pads.push(pad(0, 0, { net: name, number: '1' }));
named.labels.push(label(0, 2, name));
const module = sexpr(exportKicadMod(named, { name, description: name }), 'footprint');
assert.equal(module[1], name);
assert.ok(parseBoard(exportKicadPcb(named)).nets.includes(name));
console.log('Parameter limits, arrow keys, board shapes and exported names passed.');
