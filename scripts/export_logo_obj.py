"""Export the SCI-logo volumetric geometry (visual reference mesh) to OBJ/MTL.
The runtime renders its own matching extruded primitives in static/hero3d.js.
"""
from pathlib import Path
from math import sin,cos,pi
base=Path(__file__).resolve().parents[1]/'static/assets'
verts=[]; faces=[]
def xy(x,y,z):return ((x-300)/135,(300-y)/135,z)
def add_vertex(v):verts.append(v);return len(verts)
def quad(indices,mat):faces.append((indices,mat))
def prism(points,depth,mat):
    front=[add_vertex(xy(x,y,depth)) for x,y in points]
    rear=[add_vertex(xy(x,y,-depth)) for x,y in points]
    quad(front,mat);quad(rear[::-1],mat+'Side')
    for i in range(len(points)):
        j=(i+1)%len(points)
        quad([front[i],rear[i],rear[j],front[j]],mat+'Side')
def ring(cx,cy,outer,inner,mat,segments=64):
    of=[];ob=[];inf=[];inb=[]
    for i in range(segments):
        a=i*2*pi/segments
        for dest,r,z in [(of,outer,.23),(ob,outer,-.2),(inf,inner,.23),(inb,inner,-.2)]:
            dest.append(add_vertex(xy(cx+r*cos(a),cy+r*sin(a),z)))
    for i in range(segments):
        j=(i+1)%segments
        quad([of[i],of[j],inf[j],inf[i]],mat)
        quad([ob[j],ob[i],inb[i],inb[j]],mat+'Side')
        quad([of[j],of[i],ob[i],ob[j]],mat+'Side')
        if inner>0:quad([inf[i],inf[j],inb[j],inb[i]],mat+'Side')
prism([(115,355),(211,355),(392,52),(289,52)],.2,'SCI_LightGreen')
prism([(189,566),(286,566),(467,254),(359,254)],.2,'SCI_Green')
ring(414,520,49,12,'SCI_Charcoal')
ring(437,452,22,0,'SCI_Mint')
obj=['# SCI Connect - volumetric logo reference mesh','# Based on original SCI brand mark; model for presentation use','mtllib sci-logo-extruded.mtl','o SCI_Logo_3D']
for x,y,z in verts:obj.append(f'v {x:.7f} {y:.7f} {z:.7f}')
material=''
for indices,mat in faces:
    if mat!=material:obj.append('usemtl '+mat);material=mat
    if len(indices)==4:
        a,b,c,d=indices;obj.extend([f'f {a} {b} {c}',f'f {a} {c} {d}'])
    elif len(indices)==3:obj.append('f '+' '.join(map(str,indices)))
(base/'sci-logo-extruded.obj').write_text('\n'.join(obj)+'\n')
mtl='''# SCI Connect V2 3D logo material reference\nnewmtl SCI_LightGreen\nKd 0.43 0.78 0.38\nKs 0.30 0.50 0.31\nNs 150\nnewmtl SCI_LightGreenSide\nKd 0.10 0.36 0.20\nKs 0.30 0.50 0.31\nNs 100\nnewmtl SCI_Green\nKd 0.08 0.65 0.30\nKs 0.29 0.48 0.32\nNs 150\nnewmtl SCI_GreenSide\nKd 0.04 0.29 0.16\nKs 0.21 0.42 0.22\nNs 90\nnewmtl SCI_Charcoal\nKd 0.13 0.22 0.23\nKs 0.56 0.60 0.55\nNs 170\nnewmtl SCI_CharcoalSide\nKd 0.06 0.12 0.12\nKs 0.28 0.40 0.32\nNs 70\nnewmtl SCI_Mint\nKd 0.65 0.88 0.62\nKs 0.70 0.86 0.65\nNs 200\nnewmtl SCI_MintSide\nKd 0.17 0.47 0.28\nKs 0.45 0.65 0.48\nNs 130\n'''
(base/'sci-logo-extruded.mtl').write_text(mtl)
print('Model OBJ:',len(verts),'vertices',len(faces),'faces')
