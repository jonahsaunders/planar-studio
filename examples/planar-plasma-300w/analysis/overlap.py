"""Projected adjacent-layer copper overlap. Flat dielectric approximation only."""
import os,json,math,csv
from pathlib import Path
import numpy as np
from PIL import Image,ImageDraw
os.chdir(Path(__file__).resolve().parent);geom=json.load(open('winding.json'))
def raster(name,k):
 g=geom[name];im=Image.new('1',(k*168,k*80));a=ImageDraw.Draw(im)
 xy=[((x-140)*k,(y-40)*k) for x,y in g['points']];r=int(g['width']*k/2)
 a.line(xy,1,width=2*r)
 for x,y in xy:a.ellipse((x-r,y-r,x+r-1,y+r-1),1)
 return np.asarray(im)
rows=[]
for res in [8,16,32]:
 for n,m,d in [('SW_B','SEC_B',1.24),('SW_A','SW_B',.24),('SEC_A','SEC_B',.24)]:
  area=np.sum(raster(n,res)&raster(m,res))/res**2
  rows.append(dict(grid_mm=1/res,a=n,b=m,d_mm=d,overlap_mm2=area,plate_pF=8.854e-12*4.2*(area*1e-6)/(d*1e-3)*1e12))
print(rows[-3:])
with open('overlap.csv','w',newline='') as f:
 w=csv.DictWriter(f,fieldnames=list(rows[0]));w.writeheader();w.writerows(rows)
