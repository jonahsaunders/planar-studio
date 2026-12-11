import {stackConfig} from './stack.js';
import { filterStudyConfig } from '../ws/filter.js';
import { captureFabricationStack } from './fabrication.js';

export const DESIGN_SCHEMA = 2;

// Freeze the effective dielectric and foil dimensions, independent of the next
// board. A user can explicitly reselect the KiCad physical stack to resynthesize.
export function portableConfig(kind, config, board) {
  const effective = kind === 'filter' ? filterStudyConfig(config, board) : ['inductor','wireless','current','transmission'].includes(kind) ? stackConfig(config,board) : config;
  return { ...effective, _schemaVersion: DESIGN_SCHEMA };
}

export function designFile(kind, name, config, board, version, summary, sections) {
  let copperLayers;
  if (board?.copperLayers?.length) {
    try { copperLayers = captureFabricationStack(board); }
    catch { /* Old IPC versions give names without physical dimensions. */ }
  }
  return { kind, name, version, schemaVersion: DESIGN_SCHEMA,
    config: portableConfig(kind, config, board), copperLayers, summary, results: sections };
}

export function readDesign(entry, fallback, workspaces, names) {
  if (!entry?.config || typeof entry.config !== 'object' || Array.isArray(entry.config))
    throw new Error('Expected a design configuration object.');
  const kind = entry.kind || fallback;
  if (!Object.hasOwn(workspaces, kind)) throw new Error('Unknown design workspace.');
  const schema = entry.schemaVersion ?? entry.config._schemaVersion ?? 1;
  if (![1, DESIGN_SCHEMA].includes(schema) ||
      (entry.config._schemaVersion != null && entry.config._schemaVersion !== schema))
    throw new Error('Unsupported or inconsistent design version. Check for a newer Planar Studio.');
  const config = { ...workspaces[kind].defaults(), ...entry.config };
  delete config._schemaVersion;
  if (kind === 'transformer' && entry.config.operatingLinked === undefined) config.operatingLinked = false;
  if (kind === 'filter') {
    if (entry.config.rfStackSource === undefined) config.rfStackSource = 'manual';
    if (entry.config.rfTerminal === undefined && schema === 1)
      config.rfTerminal = config.padDrill > 0 ? 'drilled' : 'surface';
    if (!['drilled', 'surface'].includes(config.rfTerminal)) throw new Error('Unknown RF terminal type.');
    if (![config.subH, config.subT, config.subEr].every(v => Number.isFinite(v) && v > 0))
      throw new Error('Invalid filter substrate dimensions.');
  }
  const name = typeof entry.name === 'string' && entry.name.trim() ? entry.name : names[kind];
  return { kind, name, config };
}
