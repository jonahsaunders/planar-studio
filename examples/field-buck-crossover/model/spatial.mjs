// Same physical probe scans the whole winding at a fixed 5 mm height.
import fs from 'node:fs'
import {getM} from './model.mjs'
let rows=['board,x_from_mark_mm,y_from_mark_mm,M_pH']
for(let k of ['A','B']){
 const p=JSON.parse(fs.readFileSync(k+'.json')).path;
 const m=getM([...p,p[0]],.30)
 let max=0,loc
 for(let i=-24;i<=24;i++)for(let j=-26;j<=26;j++){
 const x=i/2,y=j/2,v=m(x+.4,y,5); rows.push([k,x,y,v.toFixed(4)].join(','))
 if(Math.abs(v)>max){max=Math.abs(v);loc=[x,y]}
 }
 console.log(k,max,loc)
}
fs.writeFileSync('spatial.csv',rows.join('\n')+'\n')
