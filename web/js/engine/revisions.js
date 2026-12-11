import {clone} from './transformer-project.js';
import {stamp} from './analysis-results.js';

// Keep datasets in the project exactly once. Revisions freeze the model,
// settings, requirements and stack, never another copy of the project tree.
const shared=['checkpoints','candidates','studies','transformerTests','calibrations','searchResults','measurementRecords','measurement'];
const attachments=['revisions','results','measuredSRF'];
export function snapshot(name,c,board){
  if(!name.trim())throw Error('Name this revision first.');
  const config={...c,studio:{...c.studio}};
  for(const k of shared)delete config[k];
  for(const k of attachments)delete config.studio[k];
  const stack=board?.copperLayers?{copperLayers:board.copperLayers,layerCount:board.copperLayers.length}:null;
  return clone({name:name.trim().slice(0,70),date:new Date().toISOString(),config,board:stack,revision:stamp(c,stack)});
}
export function restore(rev,current){
  if(!rev?.config||typeof rev.config!=='object'||Array.isArray(rev.config))throw Error('Incomplete revision.');
  const next=clone(rev.config);
  next.studio={...next.studio};
  for(const k of shared)if(k in current)next[k]=current[k];
  for(const k of attachments)if(k in (current.studio||{}))next.studio[k]=current.studio[k];
  return next;
}
