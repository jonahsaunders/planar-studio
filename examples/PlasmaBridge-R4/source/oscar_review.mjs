// Stream a normalized, single-window export. Only stdout receives the summary.
import {recorder} from './oscar_log.mjs';
import {createReadStream} from 'node:fs';
import {createHash} from 'node:crypto';
import {createInterface} from 'node:readline';
if(process.argv.length!==3)throw Error('Supply one local normalized CSV path');
const file=createReadStream(process.argv[2]);
const hash=createHash('sha256');
const log=recorder();
file.on('data',chunk=>hash.update(chunk));
for await(const line of createInterface({input:file,crlfDelay:Infinity}))log.push(line);
const {preview,...summary}=log.finish();
console.log(JSON.stringify({...summary,sha256:hash.digest('hex')},null,2));
