"""Gate drive, the same for both legs. x is the leg's centre line.
High side: the gate signal runs on In2 under its own return, a wide LX track on the top layer, and comes up at the gate resistor.
Low side: straight up the top layer. The bottom layer carries no gate signal."""
from digital import lay
F,I2='F.Cu','In2.Cu'
T,VIA=[],[]
for x,n,c,r,d in((46.0,1,16,1,'D2'),(32.0,2,22,7,'D3')):
    U=f'U{n}';p=lambda dx,y:(round(x+dx,4),y);qh,ql=('Q1','Q2') if n==1 else ('Q3','Q4')
    C=lambda k:f'C{c+k}';R=lambda k:f'R{r+k}'
    BST,LX,OH,GH,OL,GL,BR,V=f'BST{n}',f'LX{n}',f'OH{n}',f'GH{n}',f'OL{n}',f'GL{n}',f'BR{n}','+12V_DRV'
    T+=[(BST,F,.6,U+'.16',C(4)+'.1'),(BST,F,.6,C(4)+'.1',C(5)+'.1'),(BST,F,.5,C(5)+'.1',p(-3.95,67.5),p(-4.7,66.75),d+'.1'),
        (LX,F,.6,U+'.14',C(4)+'.2'),(LX,F,.6,C(4)+'.2',C(5)+'.2'),(LX,F,.8,C(5)+'.2',p(-2.4,68.6),p(-3.0,68.0),p(-3.0,61.6)),
        (OH,F,.5,U+'.15',p(-3.175,72.63)),(OH,I2,.6,p(-3.175,72.63),p(-3.175,55.4),p(-1.275,53.5),p(3.6,53.5)),(OH,F,.5,p(3.6,53.5),R(2)+'.1'),
        (GH,F,.5,R(2)+'.2',qh+'.4'),(GH,F,.4,R(2)+'.2',R(3)+'.1'),
        (BR,F,.8,d+'.2',R(1)+'.1'),(V,F,.6,R(1)+'.2',p(-8.0,75.1)),
        (V,F,.6,U+'.11',C(2)+'.1'),(V,F,.5,C(2)+'.1',C(3)+'.1'),(V,F,.5,p(1.905,72.62),p(0.9,72.62)),(V,I2,.6,p(0.9,72.62),p(0.9,75.3)),
        ('PGND',F,.6,U+'.9',C(2)+'.2'),
        (OL,F,.3,U+'.10',p(3.175,68.4)),(OL,F,.5,p(3.175,68.4),R(4)+'.1'),(GL,F,.5,R(4)+'.2',p(3.2,65.0),p(1.91,63.71),ql+'.4'),(GL,F,.4,p(3.2,64.6),R(5)+'.1')]
    VIA+=[(OH,*p(-3.175,72.63)),(OH,*p(3.6,53.5)),(V,*p(-8.0,75.1)),(V,*p(0.9,72.62))]
T+=[('+12V_DRV',I2,.8,'PS2.4',(22.0,77.88),(24.58,75.3),(46.9,75.3)),('+12V_DRV',I2,.6,(24.0,75.1),(24.4,75.5)),('+12V_DRV',I2,.6,(38.0,75.1),(38.2,75.3)),('+12V_DRV',F,.8,'PS2.4',(13.8,77.88),'C6.1'),
    ('CT_A',F,.5,'T2.1',(55.15,53.2),(57.24,55.29),'D38.3'),('CT_B',F,.5,'T2.3',(58.85,52.8),(61.34,55.29),'D39.3')]
def draw(b,N):
    for n,l,w,*p in T: lay(b,N[n],l,w,p)
    for n,x,y in VIA: b.via(N[n],x,y,0.6,0.3)
