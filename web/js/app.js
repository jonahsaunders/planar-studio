import {pullTracks} from './engine/sync.js';
import {recovery} from './ui/drafts.js';
let drafts;
import {objects,hit,inspect} from './ui/selection.js';
import {stackConfig} from './engine/stack.js';
/* ============================================================================
   PLANAR STUDIO — application shell.

   Holds the state, owns the canvas, and decides when to recompute.

   Recomputation is two-phase on purpose. Geometry is cheap and runs on every
   keystroke, so the drawing tracks the slider under your finger. The field
   solve is not cheap — a sixteen-layer winding is a few thousand filaments and
   a full partial-inductance sum over them — so it waits for a pause. The
   result is a tool that feels immediate while still doing the real arithmetic,
   which is the opposite of the usual trade where the numbers are fast because
   they are approximations.
   ========================================================================= */

import { simulationPackage } from './engine/simulation.js';
import { modelEvidence } from './engine/evidence.js';
import { requirementStatus } from './engine/guided.js';
import { workflow } from './ui/workflow.js';
import { designFile, portableConfig, readDesign } from './engine/design-file.js';
import * as bridge from './bridge.js';
import { Panel, el, icon, ICONS, tile, specTable, noteList, num } from './ui/controls.js';
import { mountModal } from './ui/modal-focus.js';
import { fabricationEditor } from './ui/fabrication.js';
import { Viewport } from './ui/canvas.js';
import { LineChart, legendFor } from './ui/charts.js';
import { openDesignTools, withMeasurements } from './ui/design-tools.js';
import { DesignHistory, checkpoint } from './engine/design-history.js';
import { buildPlacementReview } from './engine/placement-review.js';
import { enforceFabrication, fabricationFindings, fabricationPatch } from './engine/fabrication.js';
import { starterProjects, hardwareExamples } from './engine/starter-projects.js';
import { windingSetup } from './engine/winding-stack.js';
import { openPlacementReview } from './ui/transformer-review.js';
import { transformerDossier } from './engine/transformer-handoff.js';
import { zipTextFiles } from './engine/zip-text.js';
import { applyBoardContext } from './ws/common.js';
import { boundsCopper } from './engine/artwork.js';
import { exportKicadMod, exportKicadPcb, exportSvg, exportDxf, exportJson, exportSpec, estimate } from './engine/exporters.js';

import * as wsInductor from './ws/inductor.js';
import * as wsMotor from './ws/motor.js';
import { constructionFiles } from './engine/planar-constructions.js';
import * as wsFilter from './ws/filter.js';
import * as wsAntenna from './ws/antenna.js';
import * as wsTransformer from './ws/transformer.js';

import { desktop,thumbnail } from './ui/desktop.js';
import { manufacturing } from './ui/manufacturing.js';
import { simulations } from './ui/simulation.js';
import { stamp } from './engine/analysis-results.js';
import { instruments } from './ws/instruments.js';
const WORKSPACES = { ...instruments, inductor: wsInductor, motor: wsMotor, filter: wsFilter, antenna: wsAntenna, transformer: wsTransformer };
const newDesignId = () => crypto.randomUUID();

/* ------------------------------------------------------------------ state */

const app = {
  ws: 'inductor',
  configs: {
    ...Object.fromEntries(Object.entries(instruments).map(([key,w])=>[key,w.defaults()])),
    inductor: wsInductor.defaults(),
    motor: wsMotor.defaults(),
    filter: wsFilter.defaults(),
    antenna: wsAntenna.defaults(),
    transformer: wsTransformer.defaults(),
  },
  names: { ...Object.fromEntries(Object.entries(instruments).map(([key,w])=>[key,w.prefix])), inductor: 'L1', motor: 'M1', filter: 'FL1', antenna: 'ANT1', transformer: 'T1' },
  designIds: Object.fromEntries(Object.keys(WORKSPACES).map(kind => [kind, newDesignId()])),
  result: null,
  panel: null,
  view: null,
  charts: new Map(),
  boardApplied: false,
  dirtyWorkspaces: new Set(),
};

const $ = (id) => document.getElementById(id);
const buttonById=id=>/** @type {HTMLButtonElement} */($(id));
const nameInput=()=>/** @type {HTMLInputElement} */($('design-name'));
const current = () => WORKSPACES[app.ws];
const cfg = () => app.configs[app.ws];
const histories = new Map();
let transformerStep = 'requirements';
function history() { if(!histories.has(app.ws))histories.set(app.ws,new DesignHistory(cfg()));return histories.get(app.ws); }
function record(label='Edit settings') { history().record(cfg(),label); }
function restoreHistory(direction) {
  const state=history()[direction]();if(!state)return;
  Object.keys(cfg()).forEach(k=>delete cfg()[k]);Object.assign(cfg(),state);
  app.dirtyWorkspaces.add(app.ws);app.fitPending=true;renderRail();scheduleQuick();
}

/* ------------------------------------------------------------------ theme */

function setTheme(mode) {
  document.documentElement.dataset.theme = mode;
  try { localStorage.setItem('planar.theme', mode); } catch { /* private mode */ }
  if (app.view) app.view.draw();
  app.charts.forEach((c) => c.draw());
}

function initTheme() {
  let saved = null;
  try { saved = localStorage.getItem('planar.theme'); } catch { /* private mode */ }
  const system = window.matchMedia('(prefers-color-scheme: light)').matches ? 'light' : 'dark';
  setTheme(saved || system);
}

/* ------------------------------------------------------------------ toast */

let toastSeq = 0;
function toast(message, kind = 'ok', opt = {}) {
  const host = $('toasts');
  const id = ++toastSeq;
  const paths = { ok: ICONS.ok, warn: ICONS.warn, error: ICONS.err, info: ICONS.info };
  const mark = icon(paths[kind] || ICONS.info, 15);
  mark.classList.add('ic');
  const node = el('div', { class: 'toast', dataset: { kind, id } },
    mark,
    el('div', {},
      el('div', { text: message }),
      opt.path ? el('div', { class: 'path', text: opt.path }) : null),
    el('span', { class: 'x', text: '✕', onClick: () => node.remove() }));
  host.append(node);
  if (!opt.sticky) setTimeout(() => node.remove(), opt.ms || 5200);
  return node;
}

/* ------------------------------------------------------- compute pipeline */

let quickTimer = 0;
let fullTimer = 0;
let lastSolveMs = 0;

function scheduleQuick() {
  drafts?.update();
  $('side').querySelector('.object-inspector')?.remove();
  if (quickTimer) return;
  quickTimer = requestAnimationFrame(() => {
    quickTimer = 0;
    runCompute(true);
  });
}

function scheduleFull(delay = 130) {
  drafts?.update();
  clearTimeout(fullTimer);
  fullTimer = window.setTimeout(() => runCompute(false), delay);
}

function designBoard() {
  const profile = cfg().fabricationProfile;
  return profile?.stack ? {
    copperLayers: profile.stack, layerCount: profile.stack.length, fabricationName: profile.name,
  } : bridge.state.context;
}

function environment(board = designBoard()) {
  // Preview and file export can use the design stack. Placement always checks
  // the actual destination, including edits made since the last board refresh.
  const useDesignStack = board?.layerCount === 0
    || (app.ws === 'transformer' && windingSetup(cfg(), board).insufficient);
  return {
    board: useDesignStack ? null : board,
    name: app.names[app.ws],
    net: netNameFor(),
  };
}

function netNameFor() {
  const ctx = bridge.state.context;
  const wanted = ['filter', 'antenna'].includes(app.ws) ? 'RF' : 'COIL';
  if (ctx && ctx.nets && ctx.nets.length) {
    // Prefer a net the board already has, since the API cannot create one.
    const exact = ctx.nets.find((n) => n === wanted);
    if (exact) return exact;
  }
  return wanted;
}

function runCompute(quick) {
  const ws = current();
  const t0 = performance.now();
  let res;
  try {
    enforceFabrication(cfg(), cfg().fabricationProfile);
    res = ws.compute(cfg(), environment(), { quick });
  } catch (err) {
    app.result = null;
    studio?.clear();
    syncKiCadActions();
    app.view.setArtwork(null, []);
    app.view.setHandles([]);
    app.charts.forEach(c => c.destroy());
    app.charts.clear();
    $('side').replaceChildren();
    $('st-solve').textContent = 'Fix parameters to continue';
    $('st-algo').textContent = 'geometry failed';
    ws.updateWorkflow?.(cfg(),null,err.message);
    toast(`Could not build the geometry: ${err.message}`, 'error');
    return false;
  }
  if (!quick) lastSolveMs = performance.now() - t0;
  app.result = res;
  syncKiCadActions();
  res.configSignature=JSON.stringify(cfg());
  if(!quick)ws.updateWorkflow?.(cfg(),res);

  app.view.selection=null;
  app.view.setArtwork(res.art, ws.layerList(cfg(), res));
  renderLayerChips(ws.layerList(cfg(), res));
  refreshHandles();
  if (app.fitPending) { app.fitPending = false; app.view.fit(res.bounds); }

  renderStatus(res, quick);
  if (quick) {
    scheduleFull();
  } else {
    renderSide(res);
    studio?.update({kind:app.ws,c:cfg(),r:res,board:designBoard()});
    for(const key of ['_verification','_terminals'])app.panel.fields.get(key)?.set?.();
  }
  return true;
}

function refreshHandles() {
  const ws = current();
  if (!app.result) return;
  const hs = ws.handles(cfg(), app.result, api);
  app.view.setHandles(app.view.show.handles ? hs : []);
}

/* Public surface the workspaces use to write back into the config. */
const api = {
  config: cfg,
  workflowStep: () => transformerStep,
  navigateTransformer(step) {api.reviewHost?.dispose?.();transformerStep=step;app.panel.sync();const page=$('transformer-page');if(page)page.scrollTop=0;$(`transformer-tab-${step}`)?.focus();},
  focusField(key,step='windings') {api.navigateTransformer(step);const node=app.panel.fields.get(key)?.node;if(node){const group=node.closest('details');if(group)group.open=true;node.scrollIntoView?.({block:'center'});node.querySelector('input,select,button')?.focus();}},
  tryGeometryPatch(patch) {try {current().compute({...cfg(),...patch},environment(),{quick:true});api.setMany(patch);return null;}catch(error){return error.message;}},
  undo: () => restoreHistory('undo'), redo: () => restoreHistory('redo'),
  historyState: () => history(),
  designId: () => app.designIds[app.ws],
  openExport,
  forkPlacement(){
    const kind=app.ws;
    activateDesign({kind,name:api.designName()+' copy',config:structuredClone(cfg())},newDesignId(),false);
    api.reviewPlacement();
  },
  saveFile: bridge.saveFile,
  reviewPlacement() {
    if (app.ws === 'transformer' && !['verify', 'export'].includes(transformerStep)) api.navigateTransformer('export');
    if (!runCompute(false)) return;
    const reason = app.result.art.meta.placementError;
    if (reason) { toast(reason, 'warn'); return; }
    openPlacementReview(api, app.ws, makePlacementReview);
  },
  readPlacementSnapshot: id => bridge.api.snapshot(id),
  checkPlacementRules: (placement, revision) => bridge.api.checkPlacementRules(placement, revision),
  placeReviewed: review => placeIntoBoard(review),
  result: () => app.result?.configSignature===JSON.stringify(cfg()) ? app.result : null,
  solveDesign: board => current().compute(cfg(), environment(board)),
  designName: () => app.names[app.ws],
  applyDesign(values,label='Apply design',makeCheckpoint=true) {
    history();
    const saved=app.ws==='transformer'&&makeCheckpoint ? [...(cfg().checkpoints||[]),checkpoint(cfg(),label)].slice(-5) : cfg().checkpoints;
    Object.assign(cfg(),values);
    if(app.ws==='transformer')cfg().checkpoints=saved;
    record(label);app.dirtyWorkspaces.add(app.ws); app.fitPending=true;
    renderRail();scheduleQuick();
  },
  focusWinding(layer) {
    if(app.ws!=='transformer')return;
    app.view.windingSelection=layer ? app.result?.art.tracks.find(t=>t.layer===layer) : null;
    app.view.draw();
    document.querySelectorAll('[data-transformer-layer]').forEach(n=>{if(n instanceof window.HTMLElement)n.dataset.selected=String(n.dataset.transformerLayer===layer);});
  },
  boardContext: designBoard,
  canRefreshBoard: () => !bridge.state.standalone,
  async refreshBoard() {
    try {
      const ctx = await bridge.api.context();
      bridge.state.context = ctx;
      bridge.state.lastContextAt = Date.now();
      app.boardApplied = true;
      adoptBoard(ctx);
      toast('Board settings refreshed.', 'info');
      return ctx;
    } catch (err) { toast(`Could not refresh board settings: ${err.message}`, 'error'); throw err; }
  },
  setMany(values) {
    history();
    Object.assign(cfg(), values);
    for (const [key, value] of Object.entries(values)) reconcile(key, value);
    record();
    app.dirtyWorkspaces.add(app.ws);
    app.panel.sync();
    scheduleQuick();
  },
  set(key, value) {
    if (cfg()[key] === value) return;
    history();
    cfg()[key] = value;
    reconcile(key, value);
    record();
    app.dirtyWorkspaces.add(app.ws);
    app.panel.sync();
    scheduleQuick();
  },
  setMaxTurns() {
    const res = app.result;
    if (!res || !res.coil) return;
    const max = app.ws === 'motor' ? wsMotor.maxRoutedTurns(cfg(), res, environment()) : Math.floor(res.coil.spiral.maxTurns);
    if (max < 1 && app.ws === 'motor') { toast('No complete turn fits this winding and phase routing.', 'warn'); return; }
    api.set('turns', Math.max(1, max));
    toast(`Turns set to ${Math.max(1, max)}, the most this geometry holds.`, 'info');
  },
  toast,
};

/* -------------------------------------------------------------- rendering */

/* Some parameters only make sense together. Switching a filter from a lumped
   ladder to a hairpin without moving the frequency leaves you designing a
   metre-long resonator at 100 MHz; a workspace can say so by exporting
   `reconcile`, which runs before the panel is re-synced. */
function reconcile(key, value) {
  const ws = current();
  if (ws.reconcile) ws.reconcile(cfg(), key, value);
  enforceFabrication(cfg(), cfg().fabricationProfile);
  const filterLayoutChanged = app.ws === 'filter' && ['family', 'band', 'emiTopology', 'capStyle'].includes(key);
  const motorLayoutChanged = app.ws === 'motor' && ['motorFamily', 'planarConstruction', 'crossedDrive', 'rotaryWinding'].includes(key);
  if (filterLayoutChanged || (key === 'family' && ['antenna', 'transformer'].includes(app.ws))
    || motorLayoutChanged) app.fitPending = true;
}

let stopWorkflow, studio;
function renderRail() {
  stopWorkflow?.();
  api.reviewHost?.dispose?.();api.reviewHost=null;api.overviewHost=null;
  document.getElementById('transformer-page')?.remove();
  $('app').dataset.workspace=app.ws;
  studio?.workspace();
  history();
  app.panel = new Panel($('rail'), cfg(), (key, value) => {
    reconcile(key, value);
    record();
    app.dirtyWorkspaces.add(app.ws);
    app.panel.sync();
    scheduleQuick();
  });
  app.panel.clear();
  const starter = hardwareExamples.find(entry => entry.id === cfg().starterProject)
    ?? starterProjects.find(entry => entry.kind === cfg().starterProject);
  if (starter) app.panel.group({
    key: 'starter', title: starter.name, open: true,
    fields: [starter.target, starter.edit, starter.expected].map(text => ({ type: 'note', text })),
  });
  current().rail(app.panel, api);

  // Every workspace gets the same design library at the bottom.
  app.panel.group({
    key: 'designs',
    title: 'Designs',
    open: false,
    fields: [
      {
        type: 'row',
        buttons: [
          { label: 'Save', onClick: saveDesign },
          { label: 'Save a copy…', onClick: saveDesignCopy },
          { label: 'Open…', onClick: openDesignPicker },
          { label: 'Import…', hint: 'Load a design JSON exported from here', onClick: importDesignJson },
        ],
      },
      { type: 'row', buttons: [{ label: 'Edit KiCad selection', onClick: editSelection },
        { label: 'Select on board', onClick: async () => {
          try {
            const {selected,available}=await bridge.api.selectPlacement(api.designId());
            if (!available) toast('This design has no live placement on the open board.','info');
            else toast(`Selected ${selected} of ${available} placed items in KiCad.`,selected===available?'ok':'warn');
          }
          catch (err) { toast(err.message, 'warn'); }
        } }] },
      { type: 'row', buttons: [{ label: 'Fabrication profiles…', onClick: openFabrication }] },
      { type: 'note', text: 'Saved designs live with the plugin, not with the board, so they follow you between projects.' },
    ],
  });
  current().finishRail?.(app.panel,api);
  stopWorkflow = workflow(app.panel,{
    kind:app.ws, ws:current(), id:api.designId, name:api.designName, config:cfg, env:environment, modal, toast,
    solve:()=>current().compute(cfg(),environment()), history, undo:api.undo, redo:api.redo,
    liveBoard:()=>bridge.state.context,tools:showDesignTools,reveal:revealField,
    manufacture:()=>openInspector(manufacturing),simulate:()=>openInspector(simulations),
    replace(next,label){
      history();app.configs[app.ws]=next;record(label);app.fitPending=true;
      app.dirtyWorkspaces.add(app.ws);renderRail();scheduleQuick();
    },
    apply:patch=>api.applyDesign(patch,'Apply candidate'), windings:()=>{transformerStep='windings';},
    exportFiles:openExport, place:api.reviewPlacement, canPlace:()=>bridge.state.hasBoard,
  });
  app.panel.sync();
}

function renderLayerChips(layers) {
  const host = $('layer-chips');
  host.replaceChildren();
  for (const [name, colour] of layers) {
    const on = app.view.layerVisible.get(name) !== false;
    const chip = el('button', { class: 'chip', 'aria-pressed': String(on), title: `Toggle ${name}` },
      el('span', { class: 'sw' }), el('span', { text: name }));
    chip.querySelector('.sw').style.background = colour;
    chip.addEventListener('click', () => {
      app.view.toggleLayer(name);
      pick(null);
      chip.setAttribute('aria-pressed', String(app.view.layerVisible.get(name) !== false));
    });
    host.append(chip);
  }
}

function renderStatus(res, quick) {
  const ws = current();
  const st = ws.status(cfg(), res);
  $('st-algo').textContent = st.algo;
  const b = boundsCopper(res.art);
  $('st-size').textContent = `${num(b.w, 1)} × ${num(b.h, 1)} mm`;
  const est = estimate(res.art, cfg().tolerance);
  $('st-segments').textContent = `${est.segments.toLocaleString()} segments · ${est.vias} vias`;
  $('st-solve').textContent = quick ? 'solving…' : `${st.summary} · ${lastSolveMs.toFixed(0)} ms`;
}

function pick(item) {
  if(item&&$('app').dataset.side==='off')$('t-side').click();
  inspect(app.view,$('side'),item,revealField);
}
function revealField(key,help){
  if($('app').dataset.rail==='off')$('t-rail').click();
  const layout=document.querySelector('.view-switch button');
  if($('stage').dataset.scene!=='Layout'&&layout instanceof window.HTMLButtonElement)layout.click();
  const node=app.panel.fields.get(key)?.node;
  if(node){
    const group=node.closest('details');
    if(group)group.open=true;
    node.scrollIntoView?.({block:'center'});
    node.querySelector('input,select,button')?.focus();
  }
  const art=app.result?.art;
  if(art){
    const items=/via/i.test(key)?art.vias:/pad/i.test(key)?art.pads:art.tracks;
    if(items.length)pick(items.reduce((a,b)=>(a.pts?.length||0)>=(b.pts?.length||0)?a:b));
  }
  if(help)toast(help,'info');
}
function renderSide(res) {
  const ws = current();
  const host = $('side');
  app.charts.forEach((c) => c.destroy());
  app.charts.clear();
  host.replaceChildren();

  const preview=ws.preview?.(cfg(),res,api);
  if(preview && app.ws==='transformer')host.append(preview);
  const effective = app.ws === 'filter' ? wsFilter.filterStudyConfig(cfg(), designBoard()) : app.ws==='inductor'?stackConfig(cfg(),designBoard()):cfg();
  const evidence = modelEvidence(app.ws,cfg(),res,effective);
  host.append(el('div',{class:'model-evidence'},evidence.map(text=>el('span',{text}))));
  const check=cfg().studio?.measuredSRF;
  if(check){
    const valid=check.revision===stamp(cfg(),designBoard());
    const message=!valid?'Measured resonance · previous revision':'Measured margin '+num(check.hz/cfg().freq,2)+'×'+(check.hz<3*cfg().freq?' · below 3×':'');
    host.append(el('div',{class:'model-evidence'},el('span',{class:valid&&check.hz>=3*cfg().freq?'met':'miss',text:message})));
  }
  const goals=requirementStatus(app.ws,cfg(),res);
  if(goals.length)host.append(el('div',{class:'model-evidence'},goals.map(([ok,text])=>el('span',{class:ok?'met':'miss',text:(ok?'✓ ':'Check · ')+text}))));
  const tilesData = ws.tiles(cfg(), res);
  if (tilesData.length) {
    const grid = el('div', { class: 'tiles' });
    for (const t of tilesData) grid.append(tile(t.k, t.v, t.u, t));
    host.append(grid);
  }

  if(preview && app.ws!=='transformer')host.append(preview);
  const notes = [...ws.notes(cfg(), res),
    ...fabricationFindings(res.art, cfg().fabricationProfile).map(text => ({ level: 'warn', text }))];
  if (res.art.meta.routingError) notes.unshift({ level: 'error', text: res.art.meta.routingError });
  if (notes.length) {
    host.append(el('div', { class: 'side-section' },
      el('h3', { text: 'Notes' }),
      noteList(notes.map(n=>({...n,onClick:()=>{
        const field=/via|drill/i.test(n.text)?'viaDrill':/gap|clearance|reson/i.test(n.text)?'traceS':
          /width|resistance/i.test(n.text)?'traceW':/layer/i.test(n.text)?'layers':'turns';
        revealField(field,n.text);
      }})))));
  }

  const chartSpecs = withMeasurements(ws.charts(cfg(), res), cfg(), app.ws, effective);
  if (chartSpecs.length) {
    const sec = el('div', { class: 'side-section' }, el('h3', { text: 'Response' }));
    for (const c of chartSpecs) {
      const wrap = el('div', {});
      wrap.append(el('div', { class: 'hint', style: 'margin-bottom:4px', text: c.title }));
      const canvas = el('canvas', { class: 'chart', height: 132 });
      wrap.append(canvas);
      const legend = el('div', { class: 'chart-legend' });
      wrap.append(legend);
      if (c.note) wrap.append(el('div', { class: 'hint', style: 'margin-top:4px', text: c.note }));
      sec.append(wrap);
      // Charts are created after layout so the canvas has a measured width.
      requestAnimationFrame(() => {
        if (!canvas.isConnected) return;
        const chart = new LineChart(canvas, c.spec);
        app.charts.set(`${app.ws}:${c.id}`, chart);
        chart.draw();
        legendFor(c.spec.series, legend);
      });
    }
    host.append(sec);
  }

  for (const sec of ws.spec(cfg(), res)) {
    if (!sec || !sec.rows || !sec.rows.length) continue;
    host.append(el('div', { class: 'side-section' },
      el('h3', { text: sec.title }),
      sec.note ? el('div', { class: 'hint', text: sec.note }) : null,
      specTable(sec.rows)));
  }
}

/* ------------------------------------------------------------ workspace */

function switchWorkspace(next) {
  if (next === app.ws) return;
  app.ws = next;
  app.view.windingSelection = null;
  [...document.querySelectorAll('.tab')].filter(t=>t instanceof window.HTMLButtonElement).forEach((t) => t.setAttribute('aria-selected', String(t.dataset.ws === next)));
  nameInput().value = app.names[next];
  app.charts.forEach((c) => c.destroy());
  app.charts.clear();
  renderRail();
  app.fitPending = true;
  runCompute(true);
}

/* --------------------------------------------------------------- actions */

function currentArtwork() {
  return runCompute(false) ? app.result.art : null;
}

function showDesignTools(tab = 'optimize') {
  if (instruments[app.ws] || ['antenna', 'transformer'].includes(app.ws)) tab = 'board';
  clearTimeout(fullTimer);
  if (quickTimer) { cancelAnimationFrame(quickTimer); quickTimer = 0; }
  if (!runCompute(false)) return;
  openDesignTools({
    config: cfg, kind: () => app.ws, name: () => app.names[app.ws], result: () => app.result,
    environment,
    analysisConfig: () => app.ws === 'filter' ? wsFilter.filterStudyConfig(cfg(), designBoard()) : app.ws==='inductor' ? stackConfig(cfg(),designBoard()) : cfg(),
    defaults: () => current().defaults(),
    solveMeasurement: configuration => current().compute(configuration, { name: app.names[app.ws] }),
    restoreMeasurement(configuration) {
      const evidence = { measurement: cfg().measurement, activeMeasurementId: cfg().activeMeasurementId,
        measurementRecords: cfg().measurementRecords, tools: cfg().tools,
        placementOrigin: cfg().placementOrigin, placementRotation: cfg().placementRotation,
        placementGrid: cfg().placementGrid, placementNets: cfg().placementNets };
      const restored = { ...current().defaults(), ...configuration, ...evidence, measurementFit: null };
      for (const key of Object.keys(cfg())) delete cfg()[key];
      Object.assign(cfg(), restored);
      record('Restore tested design');
      app.dirtyWorkspaces.add(app.ws);
      drafts?.update();
      app.fitPending = true;
      renderRail();
      runCompute(false);
    },
    designId: api.designId,
    dirty: () => { app.dirtyWorkspaces.add(app.ws);drafts?.update(); },
    apply(patch) {
      history();
      Object.assign(cfg(), patch); app.dirtyWorkspaces.add(app.ws);
      drafts?.update();
      record();
      renderRail(); runCompute(false);
    },
    switch(kind, tool) { switchWorkspace(kind); showDesignTools(tool); },
  }, tab);
}

function makePlacementReview(config, result, snapshot) {
  const review = buildPlacementReview(app.ws, config, result, snapshot);
  const board = app.ws === 'filter' ? snapshot : designBoard();
  return {...review,designConfig:portableConfig(app.ws,config,board)};
}

async function placeIntoBoard(review = null) {
  if (!bridge.state.hasBoard) {
    toast('No board is open in KiCad. Open a PCB and try again.', 'warn');
    return;
  }
  if (!review?.ready || review.designId !== api.designId() || review.signature !== JSON.stringify(cfg())) {
    api.reviewPlacement();
    return;
  }
  if (!runCompute(false)) return;
  const res = app.result;
  const est = estimate(res.art, cfg().tolerance);
  if (est.segments > 25000) {
    const ok = window.confirm(
      `This places ${est.segments.toLocaleString()} track segments. Boards get slow to edit above about `
      + `20,000. Raise the export tolerance to thin it out, or continue?`);
    if (!ok) return;
  }

  const btn = buttonById('btn-place');
  btn.disabled = true;
  try {
    const out = await bridge.api.place({
      name: app.names[app.ws],
      designId: review.designId,
      origin: review.origin,
      ...review.payload,
    }, {
      replace: true,replaceEdited:review.replaceEdited===true,
      expectedSnapshot: review.revision,
      expectedRules: review.rulesRevision,
      windingTerminals: review.windingTerminals,
      designConfig: review.designConfig,
      select: true,
      kind: app.ws,
      summary: current().status(cfg(), res).summary,
    });
    const bits = [`${out.created.toLocaleString()} items placed`];
    if (out.replaced) bits.push(`${out.replaced.toLocaleString()} replaced`);
    toast(`${bits.join(', ')}. One Ctrl+Z undoes all of it.`, 'ok');
    if (out.selectionWarning) toast(out.selectionWarning, 'warn');
    if (out.skipped && out.skipped.length) {
      toast(`Some items were skipped: ${out.skipped.slice(0, 3).join('; ')}`, 'warn');
    }
    bridge.reconnect();
  } catch (err) {
    if (err.kind === 'nolink') toast(`KiCad is not reachable: ${err.message}`, 'error');
    else if (err.kind === 'stale-board') { toast(err.message, 'warn'); api.reviewPlacement(); }
    else toast(err.message, 'error', { sticky: err.kind === 'exception' });
  } finally {
    btn.disabled = false;
  }
}

async function writeLibrary() {
  if (!runCompute(false)) return;
  const res = app.result;
  if (!res) return;
  const reason = res.art.meta.routingError || res.art.meta.placementError;
  if (reason) {
    toast(reason, 'warn');
    return;
  }
  const name = app.names[app.ws];
  const text = exportKicadMod(res.art, {
    name,
    tolerance: cfg().tolerance,
    description: current().status(cfg(), res).summary,
    tags: `planar studio ${app.ws}`,
    reference: ({ filter: 'FL**', antenna: 'ANT**', transformer: 'T**', motor: 'M**' })[app.ws] || 'L**',
  });
  try {
    const out = await bridge.api.writeLibrary(name, text);
    toast(`${name}.kicad_mod written. ${out.message}`, 'ok', { path: out.path });
  } catch (err) {
    if (err.kind === 'standalone' || err.kind === 'offline' || err.kind === 'noproject') {
      const saved = await bridge.saveFile(`${name}.kicad_mod`, text);
      toast(saved.local ? 'Downloaded the footprint instead.' : 'Saved the footprint.', 'warn', { path: saved.path });
    } else {
      toast(err.message, 'error');
    }
  }
}

/* ----------------------------------------------------------- export modal */

function exportOptions() {
  if (!runCompute(false)) return [];
  const res = app.result;
  const name = app.names[app.ws];
  const tol = cfg().tolerance;
  const est = estimate(res.art, tol);
  const noBoard = res.art.meta.routingError || res.art.meta.placementError;
  return [
    ...(app.ws==='transformer'?[{title:'Transformer build package (.zip)',desc:'Coordinated copper, stack and connections, terminals, core parts and analysis dossier.',file:`${name}-build.zip`,binary:true,make:()=>zipTextFiles(transformerDossier(cfg(),res,name).files)}]:[]),
    ...(res.construction ? [{ title: 'Motor construction package (.zip)', desc: 'Individual DXF drawings, available winding boards, and assembly dimensions.',
      file: `${name}-construction.zip`, binary: true, make: () => zipTextFiles(constructionFiles(res)) }] : []),
    {
      title: 'KiCad footprint (.kicad_mod)',
      disabledReason: noBoard,
      desc: 'Copper as footprint graphics and pads, preserving terminal layers. Drop the folder in as a .pretty library.',
      file: `${name}.kicad_mod`,
      make: () => exportKicadMod(res.art, { name, tolerance: tol, description: current().status(cfg(), res).summary }),
    },
    {
      title: 'KiCad board (.kicad_pcb)',
      disabledReason: noBoard,
      desc: `Real tracks, vias and nets — ${est.segments.toLocaleString()} segments, about ${(est.approxBytes / 1024).toFixed(0)} kB. Open it, or File → Append Board.`,
      file: `${name}.kicad_pcb`,
      make: () => exportKicadPcb(res.art, { tolerance: tol, boardThickness: cfg().boardT }),
    },
    {
      title: 'SVG',
      desc: res.art.meta.placementError ? 'Mechanical drawing in millimetres with separate groups for its features.' : '1 unit = 1 mm, one group per copper layer, KiCad layer colours.',
      file: `${name}.svg`,
      mime: 'image/svg+xml',
      make: () => exportSvg(res.art, { name, tolerance: tol }),
    },
    {
      title: 'DXF R12',
      desc: 'Polylines by layer, for mechanical CAD and FEA meshing (FEMM, Ansys).',
      file: `${name}.dxf`,
      make: () => exportDxf(res.art, { tolerance: tol }),
    },
    {
      title: 'Design JSON',
      desc: 'Every parameter and the computed results. Reload it here, or diff two revisions.',
      file: `${name}.json`,
      mime: 'application/json',
      make: () => exportJson(designFile(app.ws, name, cfg(), designBoard(), bridge.state.version,
        current().status(cfg(), res).summary, current().spec(cfg(), res))),
    },
    {
      title: 'Specification sheet',
      desc: 'Markdown table of every quantity, with the models and their limits named.',
      file: `${name}.md`,
      mime: 'text/markdown',
      make: () => exportSpec(current().spec(cfg(), res), {
        title: `${name} — ${current().title}`,
        subtitle: current().status(cfg(), res).summary,
        notes: current().notes(cfg(), res),
        references: REFERENCES,
      }),
    },
  ];
}

const REFERENCES = [
  'Mohan, Hershenson, Boyd & Lee. Simple accurate expressions for planar spiral inductances. IEEE JSSC 34(10), 1999.',
  'Grover. Inductance Calculations: Working Formulas and Tables. Dover, 1946.',
  'Dowell. Effects of eddy currents in transformer windings. Proc. IEE 113(8), 1966.',
  'IPC-2221B, Generic Standard on Printed Board Design, §6.2.',
  'Hammerstad & Jensen. Accurate models for microstrip computer-aided design. IEEE MTT-S, 1980.',
  'Matthaei, Young & Jones. Microwave Filters, Impedance-Matching Networks and Coupling Structures, 1980.',
  'Hong. Microstrip Filters for RF/Microwave Applications, 2nd ed., 2011.',
];

function openExport() {
  if (!app.result) return;
  const opts = exportOptions();
  if (!opts.length) return;
  const grid = el('div', { class: 'export-grid' });
  for (const o of opts) {
    const card = el('button', { class: 'export-card', type: 'button', disabled: Boolean(o.disabledReason) },
      el('span', { class: 't', text: o.title }),
      el('span', { class: 'd', text: o.disabledReason || o.desc }));
    card.addEventListener('click', async () => {
      try {
        const saved = await (o.binary?bridge.saveBytes:bridge.saveFile)(o.file, o.make(), o.mime);
        toast(saved.local ? `Downloaded ${o.file}.` : `Wrote ${o.file}.`, 'ok', { path: saved.path });
        close();
      } catch (err) { toast(`Could not export ${o.file}: ${err.message}`, 'error'); }
    });
    grid.append(card);
  }
  const buttons = [{label:'Close',onClick:close=>close()}];
  if(app.ws==='wireless')buttons.unshift({label:'Receiver board',onClick:async close=>{
    try {
      await bridge.saveFile('RX1.kicad_pcb',exportKicadPcb(app.result.receiver,{boardThickness:cfg().boardT,tolerance:cfg().tolerance}));
      close();
    } catch (err) { toast(err.message, 'error'); }
  }});
  if ((app.ws==='inductor' && (cfg().layers===1 || cfg().connection==='series'))
      || (app.ws==='antenna' && cfg().family==='patch')) {
    const label=app.ws==='antenna'?'openEMS':cfg().layers===1 && cfg().shape==='circle' && !cfg().obstacleEnabled && Number.isInteger(app.result.coil.spiral.turnsUsed) ? 'FastHenry + FEMM':'FastHenry';
    buttons.unshift({label:label+' simulation ZIP',onClick:async close=>{
      try {
        const files=simulationPackage(app.ws,cfg(),app.result);
        const saved=await bridge.saveBytes(app.names[app.ws]+'-simulation.zip',zipTextFiles(files));
        close();
        toast(saved.local?'Downloaded solver files.':'Saved solver files.','ok',{path:saved.path});
      } catch(error) {toast(error.message,'error');}
    }});
  }
  const { close } = modal('Export',grid,buttons);
}

function modal(title, body, buttons, onClose) {
  const scrim = el('div', { class: 'scrim' });
  const footer = el('footer');
  const heading = el('h2', { text: title, tabindex: -1 });
  const box = el('div', { class: 'modal', role: 'dialog', 'aria-modal': 'true', 'aria-label': title },
    el('header', {}, heading),
    el('div', { class: 'body' }, body),
    footer);
  for (const b of buttons || []) {
    footer.append(el('button', { type:'button',class: `btn ${b.variant || ''}`, text: b.label, onClick: () => b.onClick(close) }));
  }
  scrim.append(box);
  const close = mountModal(scrim, box, { initial: heading, onClose });
  scrim.addEventListener('pointerdown', (e) => { if (e.target === scrim) close(); });
  return { close, box };
}

/* -------------------------------------------------------- design library */

let pendingSave = Promise.resolve();

function prepareDesign(entry, fallback) {
  return readDesign(entry, fallback, WORKSPACES, app.names);
}

function canReplaceDesign(kind) {
  return !app.dirtyWorkspaces.has(kind) ||
    window.confirm(`Replace unsaved changes in the ${WORKSPACES[kind].title} workspace?`);
}

function activateDesign({ kind, name, config }, id, saved) {
  app.ws = kind;
  app.configs[kind] = config;
  app.names[kind] = name;
  app.designIds[kind] = id;
  if (saved) app.dirtyWorkspaces.delete(kind);
  else { app.dirtyWorkspaces.add(kind);drafts?.update(); }
  histories.delete(kind);
  app.view.windingSelection = null;
  if (kind === 'transformer') transformerStep = 'requirements';
  nameInput().value = name;
  [...document.querySelectorAll('.tab')].filter(t=>t instanceof window.HTMLButtonElement).forEach(tab => tab.setAttribute('aria-selected', String(tab.dataset.ws === kind)));
  app.charts.forEach(chart => chart.destroy());
  app.charts.clear();
  renderRail();
  app.fitPending = true;
  runCompute(false);
}

function openFabrication() {
  const controls = fabricationEditor(cfg().fabricationProfile, profile => {
    let patch = { fabricationProfile: null };
    if (profile) patch = fabricationPatch(cfg(), app.ws, profile);
    else if (app.ws === 'filter' && cfg().fabricationProfile?.stack) {
      const model = wsFilter.filterStudyConfig(cfg(), designBoard());
      patch = { ...patch, rfStackSource: 'manual', subH: model.subH, subT: model.subT, subReferenceT: model.subReferenceT };
    }
    api.setMany(patch);
  });
  modal('Fabrication profiles', controls, [{ label: 'Close', onClick: close => close() }]);
}

function openStarterProjects() {
  openProjectTemplates(starterProjects, 'Starter projects');
}

function exampleGallery(views) {
  const image = el('img', { decoding: 'async' });
  const caption = el('figcaption', { 'aria-live': 'polite' });
  const controls = el('div', { class: 'view-switch', role: 'group', 'aria-label': 'Hardware view' });
  function select(view) {
    image.src = view.image;
    image.alt = view.title + ' render';
    caption.textContent = view.caption;
    buttons.forEach((button, i) => button.setAttribute('aria-pressed', String(views[i] === view)));
  }
  const buttons = views.map(view => el('button', {
    type: 'button', text: view.title, onClick: () => select(view)
  }));
  for (const button of buttons) controls.append(button);
  select(views[0]);
  return el('figure', { class: 'example-gallery' }, controls, image, caption);
}

function openProjectTemplates(entries, title) {
  const list = el('div', { class: 'export-grid starter-projects' });
  for (const starter of entries) {
    const row = el('button', { type: 'button', class: 'export-card' },
      el('span', { class: 't', text: starter.folder ? 'Open motor winding' : starter.name }),
      el('span', { class: 'd', text: starter.target }));
    row.addEventListener('click', () => {
      const { kind, name } = starter;
      if (!canReplaceDesign(kind)) return;
      close();
      activateDesign({ kind, name, config: { ...starter.setup(WORKSPACES[kind].defaults()), starterProject: starter.id ?? kind } },
        newDesignId(), false);
    });
    if (starter.folder) {
      const folder = el('details', { class: 'example-folder', open: true },
        el('summary', { text: starter.name }),
        starter.views?.length ? exampleGallery(starter.views) : null,
        el('a', { href: 'https://github.com/jonahsaunders/planar-studio/tree/main/' + starter.folder + '#readme',
          target: '_blank', rel: 'noopener noreferrer', text: 'View project and 3D files on GitHub ↗' }),
        el('p', {}, 'Backplane folder ', el('code', { text: starter.folder })),
        row);
      if(starter.id==='haptic-dial-planar'){
        const encoder=el('button',{type:'button',class:'export-card'},
          el('span',{class:'t',text:'Open planar encoder'}),
          el('span',{class:'d',text:'View the exciter and both receivers in Position sensing.'}));
        encoder.addEventListener('click',()=>{
          if(!canReplaceDesign('position'))return;
          close();
          activateDesign({kind:'position',name:'Haptic Dial C encoder',
            config:{...instruments['position'].defaults(),motion:'annular'}},newDesignId(),false);
        });
        folder.append(encoder);
      }
      list.append(folder);
    } else list.append(row);
  }
  const { close } = modal(title, list, [{ label: 'Close', onClick: close => close() }]);
}

function saveDesign() {
  const kind = app.ws, name = app.names[kind], id = app.designIds[kind];
  const snapshot = JSON.stringify(cfg());
  const portable = portableConfig(kind, JSON.parse(snapshot), designBoard());
  app.dirtyWorkspaces.add(kind);
  pendingSave = pendingSave.then(async () => {
    try {
      await bridge.api.saveDesign(id, name, kind, portable);
      if (app.designIds[kind] === id && app.names[kind] === name && JSON.stringify(app.configs[kind]) === snapshot) {
        app.dirtyWorkspaces.delete(kind);drafts?.saved(id);
      }
      toast(bridge.STANDALONE ? `Saved “${name}” in this browser.` : `Saved “${name}”.`, 'ok');
    } catch (err) {
      if (app.designIds[kind] === id) app.dirtyWorkspaces.add(kind);
      toast(`Could not save “${name}”. ${err.message}`, 'error', { sticky: true });
    }
  });
  return pendingSave;
}

function saveDesignCopy() {
  const kind = app.ws, source = app.designIds[kind];
  const input = el('input', { type: 'text', 'aria-label': 'Copy name', value: `${app.names[kind]} copy` });
  modal('Save a copy', input, [
    { label: 'Save copy', variant: 'primary', onClick: close => {
      const name = input.value.trim();
      if (!name) { input.focus(); return; }
      const id = newDesignId(), snapshot = JSON.stringify(app.configs[kind]);
      const portable = portableConfig(kind, JSON.parse(snapshot), designBoard());
      close();
      pendingSave = pendingSave.then(async () => {
        try {
          await bridge.api.saveDesign(id, name, kind, portable);
          if (app.designIds[kind] === source && JSON.stringify(app.configs[kind]) === snapshot) {
            app.designIds[kind] = id;
            app.names[kind] = name;
            app.dirtyWorkspaces.delete(kind);drafts?.saved(source);
            if (app.ws === kind) { nameInput().value = name; scheduleQuick(); }
          }
          toast(`Saved copy “${name}”.`, 'ok');
        } catch (err) {
          toast(`Could not save copy “${name}”. ${err.message}`, 'error', { sticky: true });
        }
      });
    } },
    { label: 'Cancel', onClick: close => close() },
  ]);
}

/* Read back a design JSON export. The exported file carries the whole config,
   so this is the round trip that makes the JSON export worth having -- and the
   way a design travels between two people who are not sharing a plugin store. */
function importDesignJson() {
  const fallback = app.ws;
  const input = document.createElement('input');
  input.type = 'file';
  input.accept = '.json,application/json';
  input.addEventListener('change', async () => {
    const file = input.files && input.files[0];
    if (!file) return;
    try {
      const entry = prepareDesign(JSON.parse(await file.text()), fallback);
      if (!canReplaceDesign(entry.kind)) return;
      activateDesign(entry, newDesignId(), false);
      toast(`Imported “${entry.name}” into the ${WORKSPACES[entry.kind].title} workspace.`, 'ok');
    } catch (err) {
      toast(`That file is not a Planar Studio design: ${err.message}`, 'error');
    }
  });
  input.click();
}

async function editSelection() {
  try {
    if (bridge.STANDALONE) throw new Error('Open this tool in KiCad to edit placed copper.');
    const context = await bridge.api.context();
    if (context.ambiguousSelection) throw new Error('Select items belonging to a single design.');
    const id = context.selectedDesign;
    if (!id) throw new Error('Select a generated track, via, footprint or label in KiCad first.');
    const snapshot = await bridge.api.snapshot(id);
    const live = snapshot.previousPlacement;
    if (!live || (snapshot.boardId || snapshot.name) !== (context.boardId || context.name))
      throw new Error('The board or selection changed. Select the design again.');
    let saved;
    try { saved = await bridge.api.loadDesign(id); }
    catch (error) { if (error.kind !== 'notfound') throw error; }
    const meta = live.meta;
    if (!saved && !meta.designConfig) throw new Error('This older placement has no saved design. Open its original JSON as a new design.');
    const placed = meta.designConfig && { kind: meta.kind, name: meta.name, config: meta.designConfig };
    const entry = prepareDesign(placed || saved, meta.kind);
    if (!canReplaceDesign(entry.kind)) return;
    if (placed && saved && JSON.stringify(saved.config) !== JSON.stringify(placed.config)) {
      if (!window.confirm('The library has a different revision. Open the placed parameters? Saving them will update the library.')) return;
    }
    if(live.editState!=='unchanged'){
      const body=el('div',{class:'studio-section'},el('p',{text:'KiCad items have changed or cannot be verified. Open a copy to preserve the original placement.'}));
      const copy=()=>activateDesign({...entry,name:entry.name+' copy'},newDesignId(),false);
      const choices=[{label:'Cancel',onClick:close=>close()},{label:'Open separate copy',onClick:close=>{close();copy();}}];
      try{
        const c=entry.config,ws=WORKSPACES[entry.kind];
        const result=ws.compute(c,{board:snapshot,name:entry.name,net:netNameFor()});
        const {payload}=buildPlacementReview(entry.kind,c,result,snapshot);
        const pull=pullTracks(snapshot,payload);
        const config={...c,placementOrigin:pull.origin};
        if(pull.traceW!=null){
          if(entry.kind!=='inductor')throw Error('Only inductor width changes can be imported.');
          config.traceS=Number((c.traceW+c.traceS-pull.traceW).toFixed(6));
          if(config.traceS<=0)throw Error('Changed width leaves no winding gap.');
          config.traceW=pull.traceW;
          const check=buildPlacementReview(entry.kind,config,ws.compute(config,{board:snapshot,name:entry.name}),snapshot);
          if(pullTracks(snapshot,check.payload).traceW!=null)throw Error('New width changes the generated path.');
        }
        body.append(specTable([['Matched track segments',String(pull.segments)],['KiCad origin',pull.origin.join(', ')+' mm'],
          ['Trace width',pull.traceW==null?'Unchanged':pull.traceW+' mm']]),
          el('p',{text:'Only the displayed parameters can be imported. Review pads, vias, nets, text and other manual edits in KiCad.'}));
        choices.push({label:'Import track settings',variant:'primary',onClick:close=>{close();activateDesign({...entry,config},id,false);}});
      }catch(error){body.append(el('p',{text:error.message}));}
      choices.push({label:'Open placed parameters',onClick:close=>{close();activateDesign(entry,id,false);}});
      modal('Review KiCad changes',body,choices);return;
    }
    activateDesign(entry, id, !placed || !!saved && JSON.stringify(saved.config) === JSON.stringify(placed.config));
    toast(live.editState === 'changed' ? 'Board edits detected. Review the old copper before replacing it.'
      : placed ? 'Opened the placed revision.' : 'Opened the saved design for this older placement.', 'info');
  } catch (err) { toast(err.message, 'warn'); }
}

async function openDesignPicker(dashboard=false) {
  dashboard=dashboard===true;
  let designs = [];
  try {
    designs = (await bridge.api.listDesigns()).designs || [];
  } catch (err) {
    toast(`Could not read the design library. ${err.message}`, 'error');
    return;
  }
  if (!dashboard&&!designs.length) {
    toast('No saved designs yet.', 'info');
    return;
  }
  const list = el('div', dashboard?{class:'project-grid'}:{ style: 'display:flex; flex-direction:column; gap:6px' });
  if(!designs.length)list.append(el('p',{text:'Use Save in Designs to add the current project here.'}));
  const fallback = app.ws;
  let loading = false;
  for (const d of designs) {
    const row = el('button', { class: 'export-card', type: 'button' },
      el('span', { class: 't', text: d.name }),
      el('span', { class: 'd', text: d.saved ? `${d.kind} · ${new Date(d.saved * 1000).toLocaleString()}` : d.kind }));
    row.addEventListener('click', async () => {
      if (loading) return;
      loading = row.disabled = true;
      try {
        const loaded = await bridge.api.loadDesign(d.id);
        if (!row.isConnected) return;
        const entry = prepareDesign(loaded, d.kind || fallback);
        if (!canReplaceDesign(entry.kind)) return;
        close();
        activateDesign(entry, d.id, true);
        toast(`Opened “${entry.name}”.`, 'ok');
      } catch (err) {
        toast(err.message, 'error');
      } finally {
        loading = row.disabled = false;
      }
    });
    list.append(row);
    if(dashboard)requestAnimationFrame(async()=>{
      if(!row.isConnected)return;
      try {
        const entry=prepareDesign(await bridge.api.peekDesign(d.id),d.kind);
        const r=WORKSPACES[entry.kind].compute(entry.config,{}, {quick:true});
        if(row.isConnected)row.prepend(thumbnail(r.art));
      }catch { /* Older projects retain their name even without a preview. */ }
    });
  }
  const {close,box}=modal(dashboard?'Projects':'Open a design',list,[
    ...(dashboard ? [
      {label:'Recover drafts',onClick:c=>{c();drafts.open();}},
      {label:'Starter projects',onClick:c=>{c();openStarterProjects();}},
      {label:'Example projects',onClick:c=>{c();openProjectTemplates(hardwareExamples, 'Example projects');}},
      {label:'Import…',onClick:c=>{c();importDesignJson();}},
      {label:'Save current',onClick:c=>{c();saveDesign();}},
    ] : []),{label:'Close',onClick:c=>c()}]);
  if(dashboard)box.classList.add('studio-modal');
}

/* ------------------------------------------------------------ link state */

let filterStackSignature;
function renderLink(st) {
  const pill = $('link-pill');
  const text = $('link-text');
  if (st.standalone) {
    pill.dataset.state = 'down';
    text.textContent = 'standalone';
    pill.title = 'Running outside the plugin, so nothing can be placed. Exports fall back to downloads.';
  } else if (!st.connected) {
    pill.dataset.state = 'down';
    text.textContent = 'KiCad offline';
    pill.title = st.error || 'No connection to KiCad.';
  } else if (!st.hasBoard) {
    pill.dataset.state = 'noboard';
    text.textContent = 'no board open';
    pill.title = `Connected to KiCad ${st.kicadVersion}. Open a PCB to place anything.`;
  } else {
    pill.dataset.state = 'live';
    text.textContent = st.boardName || 'board open';
    pill.title = `KiCad ${st.kicadVersion}`;
  }
  syncKiCadActions();
  $('st-board').textContent = st.hasBoard ? (st.boardName || 'board') : (st.connected ? 'no board' : 'offline');

  // Update board-aware controls without replacing partially typed field values.
  for (const key of ['_layerAssistant', '_windingEditor']) app.panel?.fields.get(key)?.set?.();
  const stackSignature = JSON.stringify(st.context?.copperLayers);
  if (stackSignature !== filterStackSignature) {
    filterStackSignature = stackSignature;
    if (app.ws === 'filter') {
      app.panel?.fields.get('_rfReferenceLayer')?.set();
      scheduleQuick();
    }
  }

  // First time a board appears, adopt its stack-up.
  if (st.hasBoard && st.context && !app.boardApplied) {
    app.boardApplied = true;
    adoptBoard(st.context);
  }
}

function syncKiCadActions() {
  const reason = app.result?.art.meta.placementError;
  buttonById('btn-place').disabled = !bridge.state.hasBoard || !!reason;
  $('btn-place').title = reason || 'Place this design into the open board';
  buttonById('btn-library').disabled = !!reason;
  $('btn-library').title = reason || 'Write a .kicad_mod into the project library';
}

function adoptBoard(ctx) {
  const notes = [];
  for (const key of Object.keys(app.configs)) {
    if (app.configs[key].fabricationProfile) continue;
    const { applied, cfg: next } = applyBoardContext(app.configs[key], ctx);
    Object.assign(app.configs[key], next);
    histories.get(key)?.record(app.configs[key],'Refresh board stackup');
    if (key === app.ws && applied.length) notes.push(...applied);
  }
  if (ctx.epsR > 1.2 && !('fabricationProfile' in app.configs.transformer && app.configs.transformer.fabricationProfile)) {
    app.configs.transformer.dielectricEr = Number(ctx.epsR.toFixed(3));
  }

  app.panel.sync();
  scheduleQuick();
  if (notes.length) {
    toast(`Adopted the board's stack-up: ${notes.join(', ')}.`, 'info', { ms: 7000 });
  }
  if (ctx.warnings && ctx.warnings.length) {
    toast(`Some board facts could not be read (${ctx.warnings.join('; ')}). The values in the panel are being used instead.`, 'warn', { ms: 8000 });
  }
}

/* The plugin is its own process. In a browser tab nothing else ends it, so
   without this every launch from KiCad would leave another one running. */
async function quitStudio() {
  if (app.dirtyWorkspaces.size && !window.confirm('Quit without saving? Recover drafts keeps a copy of unsaved changes.')) return;
  await pendingSave;
  try { await bridge.api.quit(); }
  catch (err) { toast(`Could not quit: ${err.message}`, 'error'); return; }
  bridge.stopPolling();
  app.dirtyWorkspaces.clear();
  modal('Planar Studio has stopped', el('p', { text: 'You can close this window. Open Planar Studio from PCB Editor to start again.' }), []);
}

/* ------------------------------------------------------------------ boot */

function openInspector(fn){
  if(!runCompute(false))return;
  const c=cfg();
  fn({kind:app.ws,ws:current(),c,r:app.result,board:designBoard(),current:cfg,boardNow:designBoard,name:api.designName(),id:api.designId(),
    modal,toast,exportFiles:openExport,place:api.reviewPlacement,tools:showDesignTools,
    update:patch=>api.applyDesign({studio:{...cfg().studio,...patch}},'Update project'),
    apply:patch=>api.applyDesign(patch,'Apply project changes')});
}

function wireChrome() {
  studio=desktop({
    kind:()=>app.ws, workspaces:WORKSPACES, modal,change:switchWorkspace, projects:()=>openDesignPicker(true),
    windings:()=>api.navigateTransformer('windings'),
    simulation:()=>openInspector(simulations),review:()=>openInspector(manufacturing),
    actions:{'Design revisions':()=>$('design-revisions')?.click(),'Toggle copper dimensions':()=>$('t-measure').click(),'Save current design':saveDesign,'Save a copy':saveDesignCopy,'Import design JSON':importDesignJson,
      'Fabrication profiles':openFabrication,'Edit KiCad selection':editSelection,'Fit layout':()=>$('t-fit').click(),
      'Toggle analysis':()=>$('t-side').click(),'Toggle parameters':()=>$('t-rail').click(),
      ...(bridge.STANDALONE?{}:{'Quit Planar Studio':quitStudio})},
  });
  [...document.querySelectorAll('.tab')].filter(t=>t instanceof window.HTMLButtonElement).forEach((t) => {
    t.addEventListener('click', () => switchWorkspace(t.dataset.ws));
  });

  $('design-name').addEventListener('input', (e) => {
    app.names[app.ws] = nameInput().value || 'design';
    app.dirtyWorkspaces.add(app.ws);drafts?.update();
  });

  $('btn-theme').addEventListener('click', () => {
    setTheme(document.documentElement.dataset.theme === 'dark' ? 'light' : 'dark');
  });
  $('btn-place').addEventListener('click', placeIntoBoard);
  $('btn-library').addEventListener('click', writeLibrary);
  $('btn-export').addEventListener('click', openExport);
  $('btn-tools').addEventListener('click', () => {
    const motorTool = ['stepper', 'linear', 'planar'].includes(cfg().motorFamily) ? 'motionMaps' : 'rotor';
    showDesignTools(app.ws === 'filter' ? 'tune' : app.ws === 'motor' ? motorTool : 'optimize');
  });
  $('btn-starters').addEventListener('click', openStarterProjects);
  $('link-pill').addEventListener('click', () => {
    bridge.reconnect();
    toast('Re-checking the KiCad connection…', 'info', { ms: 2500 });
  });

  $('t-fit').addEventListener('click', () => app.result && app.view.fit(app.result.bounds));
  $('t-zoomin').addEventListener('click', () => app.view.zoomBy(1.3));
  $('t-zoomout').addEventListener('click', () => app.view.zoomBy(1 / 1.3));

  const toggle = (btnId, key, after) => {
    const b = $(btnId);
    b.addEventListener('click', () => {
      const on = b.getAttribute('aria-pressed') !== 'true';
      b.setAttribute('aria-pressed', String(on));
      app.view.show[key] = on;
      if (after) after(on);
      app.view.draw();
    });
  };
  toggle('t-grid', 'grid');
  toggle('t-vias', 'vias');
  toggle('t-labels', 'labels');
  toggle('t-measure','dimensions');
  toggle('t-handles', 'handles', () => refreshHandles());

  $('t-rail').addEventListener('click', () => {
    const a = $('app');
    a.dataset.rail = a.dataset.rail === 'on' ? 'off' : 'on';
    $('t-rail').textContent = a.dataset.rail === 'on' ? '‹' : '›';
  });
  $('t-side').addEventListener('click', () => {
    const a = $('app');
    a.dataset.side = a.dataset.side === 'on' ? 'off' : 'on';
    $('t-side').textContent = a.dataset.side === 'on' ? '›' : '‹';
    app.charts.forEach((c) => c.draw());
  });

  document.addEventListener('keydown', (e) => {
    if (e.defaultPrevented || document.querySelector('[aria-modal="true"]')) return;
    if (e.target instanceof window.Element && e.target.matches('input, select, textarea')) return;
    if((e.ctrlKey||e.metaKey)&&['z','y'].includes(e.key.toLowerCase())){e.preventDefault();restoreHistory(e.key.toLowerCase()==='y'||e.shiftKey?'redo':'undo');return;}
    if ((e.ctrlKey || e.metaKey) && e.key.toLowerCase() === 's') { e.preventDefault(); saveDesign(); return; }
    if ((e.ctrlKey || e.metaKey) && e.key === 'Enter') { e.preventDefault(); placeIntoBoard(); return; }
    if (e.ctrlKey || e.metaKey || e.altKey) return;
    if (e.key.toLowerCase()==='d') $('t-measure').click();
    if (e.key === 'f' || e.key === 'F') { if (app.result) app.view.fit(app.result.bounds); }
    if (e.key === 'g' || e.key === 'G') $('t-grid').click();
    if (e.key === 'h' || e.key === 'H') $('t-handles').click();
    if (e.key === 'l' || e.key === 'L') $('t-labels').click();
    if (e.key === '1') switchWorkspace('inductor');
    if (e.key === '2') switchWorkspace('motor');
    if (e.key === '3') switchWorkspace('filter');
    if (e.key === '4') switchWorkspace('antenna');
    if (e.key === '5') switchWorkspace('transformer');
  });

  window.addEventListener('beforeunload', (e) => {
    if (!app.dirtyWorkspaces.size) return;
    e.preventDefault();
    e.returnValue = '';
  });
}

function boot() {
  initTheme();
  $('version').textContent = ` ${bridge.state.version}`;

  app.view = new Viewport($('view'), {
    onPick:(x,y)=>pick(hit(objects(app.view.art,app.view),x,y,app.view.scale)),
    onHover: (info) => {
      const r = $('readout');
      if (!info) { r.textContent = '—'; return; }
      const extra = info.handle ? `  ·  ${info.handle.hint}` : '';
      r.textContent = `${info.x.toFixed(3)}, ${info.y.toFixed(3)} mm${extra}`;
    },
    onHandleDrag: (handle, wx, wy) => { if (handle.drag) handle.drag(wx, wy); },
    onHandleDone: () => scheduleFull(30),
  });

  $('view').addEventListener('keydown',e=>{
    if(e.key==='Escape')pick(null);
    const step={ArrowRight:1,ArrowDown:1,ArrowLeft:-1,ArrowUp:-1}[e.key];
    if(!step)return;
    e.preventDefault();
    const items=objects(app.view.art,app.view),i=items.indexOf(app.view.selection?.[0]);
    if(items.length)pick(items[i===-1?(step>0?0:items.length-1):(i+step+items.length)%items.length]);
  });
  bridge.onBusy((busy) => { $('busy').hidden = !busy; });
  bridge.onStatus(renderLink);

  drafts=recovery({app,modal,toast,portable:()=>portableConfig(app.ws,cfg(),designBoard()),
    restore:entry=>{
      const design=prepareDesign(entry,app.ws);
      if(!canReplaceDesign(design.kind))return false;
      activateDesign({...design,name:design.name+' recovered'},newDesignId(),false);
      return true;
    }});
  wireChrome();
  renderRail();
  app.fitPending = true;
  runCompute(true);

  bridge.startPolling();
  if (bridge.STANDALONE) {
    renderLink(bridge.state);
    toast('Running outside KiCad — design and export work, placing does not.', 'info', { ms: 6000 });
  }
}

if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', boot);
else boot();
