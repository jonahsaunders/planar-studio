"""Replot S3 copper from KiCad 10 with kicad-cli on PATH and PyMuPDF installed.

Run from any directory. Only review illustrations are produced. All views look
through the component side. Do not mirror individual layers for comparison.
"""
from collections import Counter
from pathlib import Path
import json
import re
import subprocess
import tempfile
import xml.etree.ElementTree as ET

import pymupdf

ROOT = Path(__file__).resolve().parents[1]
STEM = "PA300ONE_S3"
DEST = ROOT / "review" / "layers"
LAYERS = [
    ("F.Cu",   "Front copper",  "#ffaf76", "SW_A"),
    ("In1.Cu", "Inner copper 1", "#5de4c6", "SW_B"),
    ("In2.Cu", "Inner copper 2", "#adaaff", "SEC_B"),
    ("B.Cu",   "Back copper",   "#69caff", "SEC_A"),
]
PAPER = "#09131f"
FIELD = "#101f30"
PROFILE = "#8798ab"
WHITE = "#edf4fb"
SUB = "#b0c4d9"
W, H = 410, 370

def check(test, msg):
    if not test:
        raise ValueError(msg)

def geometry(body):
    root = ET.fromstring('<svg>'+body+'</svg>')
    return Counter((e.tag, e.get('d'), e.get('cx'), e.get('cy'), e.get('r'))
                   for e in root.iter() if e.tag in ('path','circle'))

def copper(plot, name, color, drills):
    # The only common layer is Edge.Cuts. KiCad uses white for the drill shapes.
    raw = plot.read_text(encoding='utf-8')
    body = raw[raw.index('<g '):raw.rindex('</svg>')]
    palette = set(re.findall('#[A-Fa-f0-9]{6}',body)) - {'#000000','#D0D2CD','#FFFFFF'}
    check(len(palette)==1 and '#D0D2CD' in body, f'{name} unexpected KiCad color theme')
    check('M384.0000 350.0000' in body or 'L384.0000 350.0000' in body, 'S3 outline')
    root = ET.fromstring('<svg>'+body+'</svg>')
    holes = sum(len(g) for g in root if 'fill:#FFFFFF' in g.get('style',''))
    check(holes==drills, f'{name} drill symbols {holes} vs CAM {drills}')
    styled = body.replace(palette.pop(),color).replace('#FFFFFF',FIELD)
    styled = styled.replace('stroke:#D0D2CD; stroke-width:0.1000;',
                            'stroke:'+PROFILE+'; stroke-width:0.32;')
    check(geometry(styled)==geometry(body) and PROFILE in styled, f'{name} geometry')
    # Leave a margin outside the nominal edge so that the full profile is visible.
    return f'<rect width="{W}" height="{H}" fill="{FIELD}"/><g transform="translate(10 10)">{styled}</g>'

def svg(w,h,title,body):
    return (f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}">'
            f'<title>{title}</title>\n{body}</svg>\n')

def label(x,y,t,size,c=WHITE,bold=False):
    return (f'<text x="{x}" y="{y}" font-size="{size}" fill="{c}" font-family="Helvetica" '
            f'font-weight="{"bold" if bold else "normal"}">{t}</text>')

def render(xml, path, scale):
    with pymupdf.open(stream=xml.encode(),filetype='svg') as doc:
        page=doc[0]
        page.get_pixmap(matrix=pymupdf.Matrix(scale,scale), alpha=False).save(path)

def main():
    DEST.mkdir(parents=True,exist_ok=True)
    cam=json.loads((ROOT/'cam.json').read_text())['.']
    with tempfile.TemporaryDirectory() as tmp:
        subprocess.run(['kicad-cli','pcb','export','svg','--mode-multi',
                        '--layers',','.join(q[0] for q in LAYERS),'--common-layers','Edge.Cuts',
                        '--page-size-mode','2','--exclude-drawing-sheet','--drill-shape-opt','2',
                        '--check-zones','-o',tmp,str(ROOT/(STEM+'.kicad_pcb'))], check=True)
        sheet='<rect width="1080" height="1092" fill="'+PAPER+'"/>'
        sheet+=label(24,39,'PA300ONE    /    S3     Copper layers',25,WHITE,True)
        sheet+=label(820,37,'390 x 350 mm    /    TOP VIEW',15,SUB,True)
        sheet+=label(24,65,'Each color shows one copper layer. Gray marks the profile and cutouts. The back layer is shown from above.',14,SUB)
        for i,(name,desc,color,net) in enumerate(LAYERS):
            slug='L'+str(i+1)+'-'+name.replace('.','_')
            plot=Path(tmp)/(STEM+'-'+name.replace('.','_')+'.svg')
            # Pure copper plots exclude the two unplated USB locating holes.
            panel=copper(plot,name,color,cam['PTH'])
            xml=svg(W,H,'PA300ONE S3 '+name+' from above',panel)
            (DEST/(slug+'.svg')).write_text(xml,encoding='utf-8',newline='\n')
            render(xml,DEST/(slug+'.png'),8)
            x=24+(i%2)*528
            y=115+(i//2)*483
            sheet+=label(x,y-14,'L'+str(i+1)+'    /    '+name,18,color,True)
            sheet+=label(x+153,y-14,desc,16)
            sheet+=label(x+385,y-14,'T1    /    '+net,13,SUB)
            sheet+=f'<g transform="translate({x} {y}) scale(1.17)">{panel}</g>'
        sheet+=label(24,1064,'KICAD 10     /     S3     /     ENGINEERING REVIEW ONLY',13,SUB,True)
        sheet+=label(742,1064,'Same scale and orientation on all four layers',14,SUB)
        render(svg(1080,1092,'PA300ONE S3 copper stack',sheet),DEST/'stack.png',2.5)

if __name__=='__main__':
    main()
