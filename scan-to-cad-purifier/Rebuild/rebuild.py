"""Purifier-specific reconstruction. Run 'python rebuild.py Purifier.stl'.
Use the cropped, aligned, nominal-mm STL. Housing fit from the scan.
Grille, button details and vents reconstructed by eye from the photo.
The part represents the exterior only, not a functional appliance.
"""
import numpy as np, sys, math
from scipy.optimize import least_squares
from cadpart import Part, rounded_rect as rr, rounded_rect_perimeter as perimeter, C, L, A
from pathlib import Path
import argparse
parser=argparse.ArgumentParser()
parser.add_argument("mesh",type=Path)
parser.add_argument("--slots",type=float,default=44.0)
parser.add_argument("--stages",action="store_true")
opts=parser.parse_args()
mesh=np.memmap(opts.mesh,mode="r",offset=84,dtype=[("n","3f"),("tri","(3,3)f"),("attr","u2")])
pts=mesh["tri"][:,0].astype(float)
print(f"{len(pts):,} triangles")
height=10*25.4
cap=1.5
H=height-cap
# Fit a rounded rectangle to the main side walls with a robust loss.
points=pts[(pts[:,2]>H*.08)&(pts[:,2]<H*.91),:2]
def error(x):
    d=np.abs(points)-x[:2]+x[2]
    return np.linalg.norm(np.maximum(d,0),axis=1)+np.minimum(d.max(axis=1),0)-x[2]
q=least_squares(error,H*np.array([.34,.34,.23]),loss='soft_l1',f_scale=1.25).x
W=D=6*25.4
R=round(float(q[2]),1)
assert np.allclose(q[:2]*2,[W,D],atol=3)
print("Housing   10 in tall, 6 in wide")
print(f"Corners   R{R:g} mm")
s=W/205
p=Part('Air purifier','Exterior study from a KIRI scan and reference photograph. Approximate scale.','Abs')
def stage(name):
    if opts.stages:
        p.save(name+'.plsmpart')
def loop(pts):
    return [L(a,b) for a,b in zip(pts,pts[1:]+pts[:1])]
def cut(name,z,geo,depth,up=False):
    return p.cut(p.sketch(name+' sketch',Part.offset_xy(z),geo),depth,name=name,reverse=not up)
case=p.extrude(p.sketch("Case profile",Part.XY,rr(W,D,R)),H,name="Housing")
p.appearance(case,(.39,.51,.65))
stage('01-housing')
p.fillet(case,[((0,-D/2,H),W-2*R)],13*s,name='Shoulder')
rim=15*s
hub=36*s
cut("Outlet",H,rr(W-2*rim,D-2*rim,R-rim)+[C((0,0),hub)],3*s)
band=80.0
w,d,r=W-4*s,D-4*s,R-2*s
band_id=cut("Intake band",0,rr(W+10,D+10,R+5)+rr(w,d,r),band,True)
p.fillet(band_id,[((0,-d/2,0),w-2*r)],5*s,name='Foot radius')
stage('02-shell')
# A set of curved openings between two concentric arcs for each channel.
# Determine the endpoint of each slot from the rounded-rectangle boundary.
def rad(a):
    v=np.abs([math.cos(a),math.sin(a)])
    low,high=hub,min(W,D)
    for _ in range(20):
        val=(low+high)/2
        z=val*v-np.array([W/2-R,D/2-R])
        if np.linalg.norm(np.maximum(z,0))>R-rim-2.6*s:high=val
        else:low=val
    return low
def xy(t,a):
    return (t*math.cos(a),t*math.sin(a))
geo=[]
N=36
for i in range(N):
    a=i*math.tau/N
    b=a+math.radians(32)
    outer=rad(b)
    u=np.array(xy(hub+2*s,a))
    v=np.array(xy(outer,b))
    axis=v-u
    # Same circular path, two radii. Two end lands close each profile.
    c=(v+u)/2+np.array([-axis[1],axis[0]])*.96
    unit=lambda a:(a-c)/np.linalg.norm(a-c)
    t=1.75*s
    j,k,m,n=u+unit(u)*t,v+unit(v)*t,v-unit(v)*t,u-unit(u)*t
    geo.extend([A(c,j,k),L(k,m),A(c,n,m),L(n,j)])
cut('Swirl grille',H-3*s,geo,10*s)
stage('03-grille')
p.extrude(p.sketch('Cap profile',Part.offset_xy(H),[C((0,0),hub-1*s)]),cap,name="Control cap")
detail=[C((j*3.8*s,-(7+3.4*i)*s),1*s) for i in range(4) for j in range(-4,5) if i in (1,2) or abs(j)<4]
detail+=[C((i*7*s,6*s),.8*s) for i in range(-3,4)]
cut("Indicators",H+cap,detail,1.4*s)
stage('04-control')
# Walk four straight edges and corner arcs at even spacing.
def outline(dist):
    a,b=w/2-r,d/2-r
    for cx,cy,start,length in [(a,-b,-math.pi/2,2*a),(a,b,0,2*b),(-a,b,math.pi/2,2*a),(-a,-b,math.pi,2*b)]:
        if dist<length:
            normal=np.array(xy(1,start))
            return np.array([cx,cy])+r*normal+(length-dist)*np.array([normal[1],-normal[0]]),normal
        dist-=length
        if dist<r*math.pi/2:
            normal=np.array(xy(1,start+dist/r))
            return np.array([cx,cy])+r*normal,normal
        dist-=r*math.pi/2
slots=[]
M=80
for i in range(M):
    center,n=outline((i+.5)*perimeter(w,d,r)/M)
    t=np.array([-n[1],n[0]])
    slots+=loop([center+x*s*n+y*s*t for x,y in [(-6,-2.15),(4,-2.15),(4,2.15),(-6,2.15)]])
if not 0<opts.slots<band-8*s:raise ValueError("Vent height exceeds band")
cut("Intake slots",7*s,slots,opts.slots,True)
p.save("Purifier.plsmpart")
print(f"{N} grille slots   {M} intake slots")
print(f"{len(p.doc['features'])} CAD features")
print("Wrote Purifier.plsmpart")
