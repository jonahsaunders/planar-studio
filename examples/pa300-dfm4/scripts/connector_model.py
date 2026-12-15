"""Nominal USB4110 clearance envelope, in mm. Rebuild using Python and NumPy.

The GCT sales drawing defines the outside dimensions, seating, locating pegs,
contact centres, tail widths and shell wings. Finger, insulator and wall shapes
are illustrative. Never use these approximations to qualify mating or retention.
"""
from pathlib import Path
import numpy as np

ROOT = Path(__file__).resolve().parents[1]
entities = []
solids = []


def put(expr):
    entities.append(expr)
    return "#"+str(len(entities))


def group(items):
    return "("+",".join(items)+")"


def xyz(p):
    return group(f"{v:.8f}" for v in p)


def direction(v):
    return put("DIRECTION('',"+xyz(v/np.linalg.norm(v))+")")


def point(p):
    return put("CARTESIAN_POINT('',"+xyz(p)+")")


def axis(origin, normal, ref):
    return put(f"AXIS2_PLACEMENT_3D('',{origin},{direction(normal)},{direction(ref)})")


def prism(name, polygon, length):
    """Planar analytic STEP faces from a convex polygon and extrusion vector."""
    base = np.array(polygon, dtype=float)
    if np.dot(np.cross(base[1]-base[0],base[2]-base[1]),length)<0:
        base = base[::-1]
    n = len(base)
    nodes = np.vstack((base,base+length))
    coords = [point(p) for p in nodes]
    verts = [put(f"VERTEX_POINT('',{p})") for p in coords]
    polygons = [list(reversed(range(n))),list(range(n,2*n))]
    for i in range(n):
        j = (i+1)%n
        polygons.append([i,j,j+n,i+n])
    edges, faces = {}, []
    for indices in polygons:
        loop = []
        for i,j in zip(indices,indices[1:]+indices[:1]):
            a,b = sorted((i,j))
            if (a,b) not in edges:
                vector = put(f"VECTOR('',{direction(nodes[b]-nodes[a])},1.)")
                line = put(f"LINE('',{coords[a]},{vector})")
                edges[a,b] = put(f"EDGE_CURVE('',{verts[a]},{verts[b]},{line},.T.)")
            flag = ".T." if i==a else ".F."
            loop.append(put(f"ORIENTED_EDGE('',*,*,{edges[a,b]},{flag})"))
        boundary = put(f"EDGE_LOOP('',{group(loop)})")
        outer = put(f"FACE_OUTER_BOUND('',{boundary},.T.)")
        a,b,c = nodes[indices[:3]]
        normal = np.cross(b-a,c-a)
        plane = put(f"PLANE('',{axis(coords[indices[0]],normal,b-a)})")
        faces.append(put(f"ADVANCED_FACE('',({outer}),{plane},.T.)"))
    shell = put(f"CLOSED_SHELL('',{group(faces)})")
    solids.append(put(f"MANIFOLD_SOLID_BREP('{name}',{shell})"))


def box(name,x,y,z,width,depth,height):
    a,b=x-width/2,x+width/2
    c,d=y-depth/2,y+depth/2
    prism(name,[(a,c,z),(b,c,z),(b,d,z),(a,d,z)],(0,0,height))


def connector():
    for z in (.1,2.96):
        box("housing",0,-.1875,z,6.38,6.975,.3)
    for side in (-1,1):
        for j in range(12):
            angles=np.pi*np.array([j-6,j-5])/12
            profile=[(side*(3.19+r*np.cos(a)),-3.675,1.68+r*np.sin(a))
                     for r,aa in ((1.28,angles),(1.58,angles[::-1])) for a in aa]
            prism("housing radius",profile,(0,6.975,0))
        for y in (-.825,3.105):
            box("shell land",side*4.94,y,0,1.42,1.5,.22)
            box("wing",side*4.59,y,.22,.22,1.5,1.46)
        peg=[(side*2.89+.25*np.cos(a),2.605+.25*np.sin(a),-.7)
             for a in np.arange(24)*np.pi/12]
        prism("locating peg",peg,(0,0,1.1))
        for x in (.25,.75,1.25,1.75,2.4,3.2):
            width=.45 if x>2 else .2
            box("tail",side*x,3.625,0,width,.8,.1)
    box("insulator",0,2.56,.41,6.28,1.48,2.54)
    box("tongue",0,-.42,1.39,6.1,4.48,.58)


def generate():
    entities.clear()
    solids.clear()
    app=put("APPLICATION_CONTEXT('automotive design')")
    put(f"APPLICATION_PROTOCOL_DEFINITION('international standard','automotive_design',2000,{app})")
    pc=put(f"PRODUCT_CONTEXT('',{app},'mechanical')")
    prod=put(f"PRODUCT('USB4110 envelope','USB4110 envelope','nominal only',({pc}))")
    formation=put(f"PRODUCT_DEFINITION_FORMATION('','',{prod})")
    dc=put(f"PRODUCT_DEFINITION_CONTEXT('part definition',{app},'design')")
    definition=put(f"PRODUCT_DEFINITION('design','',{formation},{dc})")
    shape=put(f"PRODUCT_DEFINITION_SHAPE('','',{definition})")
    mm=put("( LENGTH_UNIT() NAMED_UNIT(*) SI_UNIT(.MILLI.,.METRE.) )")
    rad=put("( NAMED_UNIT(*) PLANE_ANGLE_UNIT() SI_UNIT($,.RADIAN.) )")
    sr=put("( NAMED_UNIT(*) SI_UNIT($,.STERADIAN.) SOLID_ANGLE_UNIT() )")
    tol=put(f"UNCERTAINTY_MEASURE_WITH_UNIT(LENGTH_MEASURE(1.E-07),{mm},'distance','')")
    ctx=put(f"( GEOMETRIC_REPRESENTATION_CONTEXT(3) GLOBAL_UNCERTAINTY_ASSIGNED_CONTEXT(({tol})) "
            f"GLOBAL_UNIT_ASSIGNED_CONTEXT(({mm},{rad},{sr})) REPRESENTATION_CONTEXT('model','3D') )")
    origin=axis(point((0,0,0)),np.array([0,0,1]),np.array([1,0,0]))
    connector()
    rep=put(f"ADVANCED_BREP_SHAPE_REPRESENTATION('',{group([origin,*solids])},{ctx})")
    put(f"SHAPE_DEFINITION_REPRESENTATION({shape},{rep})")
    header = """ISO-10303-21;
HEADER;
FILE_DESCRIPTION(('PA300 nominal USB4110 review envelope'),'2;1');
FILE_NAME('USB4110-envelope.step','2026-12-15T00:00:00',('Planar Studio'),('Planar Studio'),'PA300','PA300','');
FILE_SCHEMA(('AUTOMOTIVE_DESIGN'));
ENDSEC;
DATA;
"""
    return header+''.join(f"#{i} = {s};\n" for i,s in enumerate(entities,1))+"ENDSEC;\nEND-ISO-10303-21;\n"


if __name__=="__main__":
    (ROOT/"hardware/USB4110-envelope.step").write_text(generate(),encoding="ascii",newline="\n")
