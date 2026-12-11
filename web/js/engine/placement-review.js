import { reviewBoardPlacement } from './boardcheck.js';
import { mapPlacementNets } from './placement-nets.js';
import { fabricationFindings } from './fabrication.js';
import { DISTRIBUTED as DISTRIBUTED_FILTERS } from './filtertune.js';
import { placementArtwork, transformerPreflight } from './transformer-handoff.js';

export function buildPlacementReview(kind, config, result, snapshot) {
  const excluded = snapshot.excludedIds || [];
  if (kind === 'transformer') {
    const review = transformerPreflight(config, result, snapshot.text, { name: snapshot.name, nets: snapshot.nets }, excluded);
    appendFabricationFindings(review, result.art, config.fabricationProfile);
    return review;
  }
  const boardSettings = config.tools?.board;
  const distributed = kind === 'filter' && DISTRIBUTED_FILTERS.includes(config.family);
  const scope = snapshot.boardId || snapshot.name;
  const saved = config.placementNets?.[scope] || {};
  const { art, groups, floating, referenceNet } = mapPlacementNets(
    placementArtwork(config, result.art), saved, distributed ? 'GND' : null, boardSettings?.groundNet || 'GND',
  );
  const seriesWinding = kind === 'inductor' && art.meta.kind === 'coil' && config.connection === 'series';
  const checked = reviewBoardPlacement(art, config, snapshot.text, excluded, {
    kind, requireNets: true, nets: snapshot.nets,
    seriesWinding, previousPlacement: seriesWinding ? snapshot.previousPlacement : null,
    distributed, groundNet: referenceNet || boardSettings?.groundNet,
    signalLayer: result.rfStack?.signal, groundLayer: result.rfStack?.reference ?? boardSettings?.groundLayer,
  });
  if (distributed && !checked.nets.includes(referenceNet)) {
    checked.issues.push({ type: 'net', message: 'Map the reference plane to an existing KiCad net.' });
    checked.ready = false;
  }
  if (['filter','motor','position','transmission','current'].includes(kind)) {
    const assigned = groups.filter(group => group.net).map(group => group.net);
    if (new Set(assigned).size !== assigned.length) {
      checked.issues.push({ type: 'net', message: 'Assign different destination nets to the separate conductor groups.' });
      checked.ready = false;
    }
  }
  appendFabricationFindings(checked, art, config.fabricationProfile);
  return { ...checked, netGroups: groups, floating };
}

function appendFabricationFindings(review, art, profile) {
  const findings = fabricationFindings(art, profile);
  if (!findings.length) return;
  review.issues.push(...findings.map(message => ({ type: 'fabrication', message })));
  review.ready = false;
}
