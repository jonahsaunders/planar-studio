"""Independent check. Integrate the Biot-Savart field of exact straight segments through the receiver disk."""
from pathlib import Path
import numpy as np,json,csv
def probe(path,loc,order=8,nang=32):
 # mm. Gauss-Legendre on u = r^2, with 0 <= u <= 4 mm^2.
 a,b=np.array(path),np.roll(np.array(path),-1,axis=0)
 d=b-a; length=np.linalg.norm(d,axis=1);d/=length[:,None]
 nodes,wt=np.polynomial.legendre.leggauss(order);theta=np.arange(nang)*2*np.pi/nang
 xy=(2*(nodes[:,None]+1))**.5*np.exp(1j*theta[None,:])
 x=xy.real.flatten()[:,None]+loc[0]-a[:,0];y=xy.imag.flatten()[:,None]+loc[1]-a[:,1];z=loc[2]-a[:,2]
 t0=x*d[:,0]+y*d[:,1]+z*d[:,2];t1=t0-length
 r2=x*x+y*y+z*z-t0*t0
 cross=d[:,0]*y-d[:,1]*x
 with np.errstate(divide='ignore',invalid='ignore'):
  v=(t0/np.sqrt(r2+t0*t0)-t1/np.sqrt(r2+t1*t1))*cross/r2
 # Integral mm^2 * 1/mm * mu0/4pi. Converted to pH.
 h=np.where(cross==0,0,v).sum(axis=1).reshape(order,nang)
 return 100*2*np.pi*np.dot(wt,h.mean(axis=1))
rows=list(csv.DictReader(open('pickup.csv')))
with open('flux_check.csv','w',newline='') as f:
 w=csv.writer(f);w.writerow(['variant','dx','dy','height','Planar_pH','disk_flux_pH','delta_pH'])
 for k in 'AB':
  p=json.load(open(k+'.json'))['path']; errors=[];peak=0
  for row in rows:
   if row['type']!=k:continue
   x,y,z,m=[float(row[s]) for s in ['dx_mm','dy_mm','z_from_front_copper_mm','M_pH']]
   if x not in (-.5,0,.5) or y not in (-.5,0,.5) or z not in (4.5,5,5.5):continue
   t=probe(p,(x+.4,y,z+p[0][2]));errors.append(abs(t-m));peak=max(peak,abs(t))
   w.writerow([k,x,y,z,m,round(t,5),round(t-m,5)])
  print(k,'max absolute difference in pH',max(errors),'independent worst |M| in pH',peak)
  assert max(errors)<.5
