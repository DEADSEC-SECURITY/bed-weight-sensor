"""Render the actual CAD tessellation and a millimeter layout drawing."""
from pathlib import Path
import json
import numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.collections import PolyCollection
from matplotlib.patches import FancyBboxPatch, Rectangle, Circle

ROOT=Path(__file__).resolve().parent
C=json.loads((ROOT/'dimensions.json').read_text())
PARTS=json.loads((ROOT/'preview_meshes.json').read_text())
BG='#f4f2ed'; INK='#193440'; MUTED='#5b6c73'; TEAL='#1f807e'
plt.rcParams.update({'font.family':'DejaVu Sans','font.size':11,'svg.fonttype':'none'})

def project(v,az=-61,elev=38):
    az,elev=np.deg2rad([az,elev])
    direction=np.array([np.cos(elev)*np.cos(az),np.cos(elev)*np.sin(az),np.sin(elev)])
    right=np.array([-np.sin(az),np.cos(az),0.])
    up=np.cross(direction,right)
    return v@np.column_stack((right,up,direction))

def draw_model(ax,parts,az=-61,elev=38):
    tris3=[]; colors=[]; allpoints=[]
    light=np.array([-.3,-.5,1.]); light=light/np.linalg.norm(light)
    for p in parts:
        v=np.asarray(p['vertices'],float)
        tris=np.asarray(p['triangles'],int)
        tri=v[tris]
        n=np.cross(tri[:,1]-tri[:,0],tri[:,2]-tri[:,0])
        mag=np.linalg.norm(n,axis=1)
        n/=np.maximum(mag[:,None],1e-10)
        projected=project(v,az,elev)
        ns=project(n,az,elev)
        keep=(ns[:,2]>1e-5)&(mag>1e-8)
        tri2=projected[tris[keep]]
        allpoints.append(projected[:,:2])
        tris3.extend(tri2)
        lum=.53+.47*np.maximum(0,n[keep]@light)
        rgb=np.array(p['color'])
        colors.extend(np.clip(rgb[None,:]*lum[:,None]+.035,0,1))
    points=np.concatenate(allpoints)
    lo,hi=points.min(axis=0),points.max(axis=0)
    pad=(hi-lo)*.065
    lo-=pad; hi+=pad
    # Rasterize the actual triangles with a depth buffer. Sorting triangles by
    # mean depth fails on broad planar CAD faces and creates false cutouts.
    width=1800
    height=int(width*(hi[1]-lo[1])/(hi[0]-lo[0]))
    pixels=np.ones((height,width,4),float)
    pixels[:,:,:3]=matplotlib.colors.to_rgb(BG)
    depth=np.full((height,width),-np.inf)
    scale=np.array([(width-1)/(hi[0]-lo[0]),(height-1)/(hi[1]-lo[1])])
    for tri,color in zip(tris3,colors):
        xy=(tri[:,:2]-lo)*scale
        x0=max(0,int(np.floor(xy[:,0].min())))
        x1=min(width-1,int(np.ceil(xy[:,0].max())))
        y0=max(0,int(np.floor(xy[:,1].min())))
        y1=min(height-1,int(np.ceil(xy[:,1].max())))
        if x1<x0 or y1<y0: continue
        a,b,c=xy
        den=(b[1]-c[1])*(a[0]-c[0])+(c[0]-b[0])*(a[1]-c[1])
        if abs(den)<1e-9: continue
        yy,xx=np.mgrid[y0:y1+1,x0:x1+1]
        u=((b[1]-c[1])*(xx-c[0])+(c[0]-b[0])*(yy-c[1]))/den
        v=((c[1]-a[1])*(xx-c[0])+(a[0]-c[0])*(yy-c[1]))/den
        w=1-u-v
        z=u*tri[0,2]+v*tri[1,2]+w*tri[2,2]
        current=depth[y0:y1+1,x0:x1+1]
        hit=(u>=-1e-7)&(v>=-1e-7)&(w>=-1e-7)&(z>current)
        current[hit]=z[hit]
        pixels[y0:y1+1,x0:x1+1,:3][hit]=color
    ax.imshow(pixels,origin='lower',extent=(lo[0],hi[0],lo[1],hi[1]),interpolation='lanczos')
    ax.set_xlim(lo[0],hi[0]); ax.set_ylim(lo[1],hi[1])
    ax.set_aspect('equal'); ax.axis('off')

fig=plt.figure(figsize=(16,10),dpi=150,facecolor=BG)
fig.text(.055,.935,'BED SENSOR HUB',color=INK,fontsize=27,fontweight='bold')
fig.text(.057,.895,'Editable FreeCAD enclosure  /  ESP32-H2 + two HX711 boards',color=MUTED,fontsize=12)
fig.text(.945,.935,'ZIP-TIE MOUNT  R3',ha='right',color=TEAL,fontsize=11,fontweight='bold')
fig.text(.945,.90,'Body 170 × 110 × 43.2 mm',ha='right',color=INK,fontsize=12)
fig.text(.945,.87,'Separate mount adds 11.2 mm',ha='right',color=MUTED,fontsize=10)
ax=fig.add_axes([.025,.24,.69,.61],facecolor=BG)
draw_model(ax,[p for p in PARTS if p['group'] in ('base','reference','adapter')])
ax2=fig.add_axes([.715,.48,.26,.30],facecolor=BG)
draw_model(ax2,[p for p in PARTS if p['group']=='lid'],az=-61,elev=58)
fig.text(.745,.455,'REMOVABLE LID',color=INK,fontsize=12,fontweight='bold')
fig.text(.745,.425,'Four M3 × 8 bolts · brass inserts',color=MUTED,fontsize=10)
fig.text(.745,.397,'Print exterior face down',color=MUTED,fontsize=10)

cards=[(.055,'01 / FRONT CONNECTIONS','Five GX16-4 panel ports','16.4 mm openings · 28 mm pitch'),(.365,'02 / BOARD SUPPORTS','Raised, removable tie mounts','Header-pin clearance beneath ESP'),(.675,'03 / POWER OPENING','Cermant 12 × 15 mm board cradle','12 × 6 mm opening · check socket height')]
for x,title,line1,line2 in cards:
    fig.patches.append(FancyBboxPatch((x,.12),.27,.105,boxstyle='round,pad=0.012,rounding_size=0.009',transform=fig.transFigure,facecolor='#e6ebe8',edgecolor='none'))
    fig.text(x+.012,.197,title,color=TEAL,fontsize=9,fontweight='bold')
    fig.text(x+.012,.166,line1,color=INK,fontsize=11)
    fig.text(x+.012,.141,line2,color=MUTED,fontsize=9)
fig.text(.055,.058,'Print the included fit coupon first. Board and connector shapes shown are clearance references, not printed parts.',color=MUTED,fontsize=10)
fig.savefig(ROOT/'enclosure-preview.png',facecolor=BG,dpi=150)
plt.close(fig)

# Rear detail uses the same actual model geometry, viewed from the power side.
fig=plt.figure(figsize=(13,8),dpi=150,facecolor=BG)
fig.text(.06,.92,'REAR POWER OPENING',color=INK,fontsize=24,fontweight='bold')
fig.text(.06,.875,'Cradle for the Cermant 12 × 15 mm PCB. Confirm socket height with the fit coupon.',color=MUTED,fontsize=11)
ax=fig.add_axes([.04,.13,.92,.67],facecolor=BG)
draw_model(ax,[p for p in PARTS if p['group'] in ('base','reference','adapter')],az=128,elev=38)
fig.text(.06,.065,'USB-C opening: 12 × 6 mm  |  Center height: 10.5 mm  |  Printed base: 2.4 mm',color=MUTED,fontsize=11)
fig.savefig(ROOT/'rear-usbc-preview.png',facecolor=BG,dpi=150)
plt.close(fig)

fig,ax=plt.subplots(figsize=(13,10),dpi=150,facecolor='white')
ax.set_aspect('equal'); ax.axis('off')
W,D=C['OuterWidth'],C['OuterDepth']; T=C['Wall']; R=C['CornerRadius']
outer=FancyBboxPatch((0,0),W,D,boxstyle=f'round,pad=0,rounding_size={R}',facecolor='#dce6e9',edgecolor=INK,lw=1.5)
ax.add_patch(outer)
ax.add_patch(FancyBboxPatch((T,T),W-2*T,D-2*T,boxstyle=f'round,pad=0,rounding_size={R-T}',facecolor='#fafbf8',edgecolor=INK,lw=.8))
for x,y in [(42,-8),(W-64,D-2)]:
    ax.add_patch(FancyBboxPatch((x,y),22,10,boxstyle='round,pad=0,rounding_size=3',facecolor='#dce6e9',edgecolor=INK,lw=.8))
for x,y in [(53,-3),(W-53,D+3)]: ax.add_patch(Circle((x,y),2.25,fill=False,edgecolor=INK,lw=.8))
ax.add_patch(Rectangle((T,T),W-2*T,30-T,facecolor='#e7eeeb',edgecolor='none'))
ax.text(W/2,20,'CONNECTOR TERMINALS + WIRING SPACE',ha='center',color=MUTED,fontsize=9)
for i in range(5):
    x=W/2+(i-2)*C['ConnectorPitch']
    ax.add_patch(Rectangle((x-8.2,-1.5),16.4,4.,facecolor='#849aa2',edgecolor=INK,lw=.8))
    ax.add_patch(Rectangle((x-10.5,2.4),21,3.,facecolor='#b0bdc2',edgecolor=INK,lw=.7))
    ax.text(x,-10.5,str(i+1),ha='center',va='center',color=INK,fontsize=10,fontweight='bold')
for i in range(2):
    x=C['HXOriginX']+i*C['HXSpacing']; y=C['HXOriginY']
    for t in (.25,.75):
        ax.add_patch(Rectangle((x+C['HXBoardLength']*t-3,y-4),6,C['HXBoardWidth']+8,facecolor='#a7b9c2',edgecolor='none'))
    ax.add_patch(Rectangle((x,y),C['HXBoardLength'],C['HXBoardWidth'],facecolor='#b7d6c6',edgecolor=TEAL,lw=1.1))
    ax.text(x+C['HXBoardLength']/2,y+C['HXBoardWidth']/2,f'HX711 {i+1}\n34 × 21',ha='center',va='center',color=INK,fontsize=9)
x,y=C['ESPOriginX'],C['ESPOriginY']
for t in (.25,.75):
    ax.add_patch(Rectangle((x-4,y+C['ESPBoardLength']*t-3),C['ESPBoardWidth']+8,6,facecolor='#a7b9c2',edgecolor='none'))
ax.add_patch(Rectangle((x,y),C['ESPBoardWidth'],C['ESPBoardLength'],facecolor='#bfcbd0',edgecolor=INK,lw=1.1))
ax.add_patch(Rectangle((x+6.1,y+C['ESPBoardLength']),13.2,C['ESPAntennaOverhang'],facecolor='#c2d8ca',edgecolor=TEAL,lw=1.))
ax.text(x+C['ESPBoardWidth']/2,y+C['ESPBoardLength']/2,'ESP32-H2\n25.4 × 48.26\nPCB',ha='center',va='center',color=INK,fontsize=9)
for ux in (x+.9,x+15.5):ax.add_patch(Rectangle((ux,y-3),9,8,facecolor='#e2e5e6',edgecolor=INK,lw=.7))
ux=C['USBHoleCenterX']
ax.add_patch(Rectangle((ux-C['USBPadWidth']/2,D-T-C['USBPadDepth']),C['USBPadWidth'],C['USBPadDepth'],facecolor='#d7e0e2',edgecolor=INK,lw=.8))
ax.text(ux,D-14,'USB-C\nmounting pad',ha='center',va='center',color=INK,fontsize=8)
ax.add_patch(Rectangle((ux-6,D-2),12,3,facecolor='#7a999f',edgecolor=INK,lw=.7))
ax.text(73,87,'Space for bridge-completion\nresistors and wire joins',ha='center',va='center',color=MUTED,fontsize=9)
for x,y in [(7,7),(W-7,7),(7,D-7),(W-7,D-7)]:
    ax.add_patch(Circle((x,y),5.2,facecolor='#a7b9c2',edgecolor=INK,lw=.7))
    ax.add_patch(Circle((x,y),2.1,facecolor='#c79b43',edgecolor=INK,lw=.7))
    ax.add_patch(Circle((x,y),1.5,facecolor='white',edgecolor=INK,lw=.5))
def dimension(a,b,label,offset=0):
    ax.annotate('',xy=a,xytext=b,arrowprops={'arrowstyle':'|-|','color':MUTED,'lw':.9})
    mx,my=(np.array(a)+b)/2
    ax.text(mx,my+offset,label,ha='center',va='bottom',color=INK,fontsize=10,bbox={'facecolor':'white','edgecolor':'none','pad':2})
dimension((0,-17),(W,-17),'170 mm',1)
ax.annotate('',xy=(-13,0),xytext=(-13,D),arrowprops={'arrowstyle':'|-|','color':MUTED,'lw':.9})
ax.text(-17,D/2,'110 mm',rotation=90,va='center',ha='center',color=INK,fontsize=10)
for x in (0,W):ax.plot([x,x],[-11,-22],color=MUTED,lw=.5)
ax.plot([-7,-18],[0,0],color=MUTED,lw=.5);ax.plot([-7,-18],[D,D],color=MUTED,lw=.5)
ax.set_xlim(-25,W+9);ax.set_ylim(-30,D+24)
fig.suptitle('BED SENSOR HUB / INTERNAL LAYOUT',x=.10,y=.94,ha='left',color=INK,fontsize=19,fontweight='bold')
fig.text(.10,.894,'All dimensions in millimeters. Reference boards shown; fit-critical dimensions are editable.',color=MUTED,fontsize=10)
fig.text(.10,.055,'Base height 38 mm + lid 5.2 mm  ·  M3 inserts + recessed socket heads  ·  USB-C: 12 × 6 mm (check socket height)',color=MUTED,fontsize=9)
fig.savefig(ROOT/'internal-layout.png',facecolor='white',dpi=150)
fig.savefig(ROOT/'internal-layout.svg',facecolor='white')
plt.close(fig)
fig=plt.figure(figsize=(14,9),dpi=150,facecolor=BG)
fig.text(.06,.93,'BRASS INSERTS + FLUSH BOLT HEADS',fontsize=22,fontweight='bold',color=INK)
fig.text(.06,.88,'Lid fasteners / four M3 × 8 socket-head bolts and four M3 × 6 × 4.2 brass inserts',fontsize=11,color=MUTED)
ax=fig.add_axes([.07,.22,.40,.59],facecolor=BG)
# A section through one assembled corner. Vertical datum: top of boss = 0.
boss=Rectangle((-5.2,-12),10.4,12,facecolor='#8aa1ac',edgecolor=INK,lw=1)
ax.add_patch(boss)
ax.add_patch(Rectangle((-1.9,-6.8),3.8,6.8,facecolor=BG,edgecolor='none'))
ax.add_patch(Rectangle((-1.7,-10),3.4,3.3,facecolor=BG,edgecolor='none'))
ax.add_patch(Rectangle((-6.7,0),13.4,5.2,facecolor='#53758a',edgecolor=INK,lw=1))
ax.add_patch(Rectangle((-1.7,0),3.4,5.2,facecolor=BG,edgecolor='none'))
ax.add_patch(Rectangle((-3.1,2),6.2,3.2,facecolor=BG,edgecolor='none'))
for sx in (-2.1,1.5):
    ax.add_patch(Rectangle((sx,-6.2),.6,6.,facecolor='#d5ab50',edgecolor='#8b6a28',lw=.6))
ax.add_patch(Rectangle((-1.5,-6),3,8,facecolor='#404c52',edgecolor=INK,lw=.6))
ax.add_patch(Rectangle((-2.75,2),5.5,3,facecolor='#404c52',edgecolor=INK,lw=.6))
ax.add_patch(Rectangle((-1.25,3.7),2.5,1.3,facecolor=BG,edgecolor='none'))
def callout(text,target,xy):
    ax.annotate(text,xy=target,xytext=xy,fontsize=9,color=INK,va='center',arrowprops={'arrowstyle':'-','color':MUTED,'lw':.8})
callout('Head 0.2 mm below lid',(2.75,5),(8.5,6.4))
callout('Ø6.2 × 3.2 recess',(3.1,3),(8.5,3.5))
callout('2.0 mm bearing web',(4.5,1),(8.5,0.2))
callout('6 mm brass insert',(2.1,-3),(8.5,-3.1))
callout('5.8 mm thread overlap',(1.4,-5),(8.5,-6.0))
callout('Ø3.8 starting bore',(-1.9,-6.5),(8.5,-8.7))
callout('Ø3.4 bolt-end relief',(1.7,-9.4),(8.5,-11.1))
ax.set_aspect('equal');ax.set_xlim(-8,29);ax.set_ylim(-14,9);ax.axis('off')
fig.text(.545,.76,'PRINT THE HARDWARE COUPON FIRST',color=TEAL,fontsize=12,fontweight='bold')
ax=fig.add_axes([.51,.32,.44,.38],facecolor=BG)
draw_model(ax,[p for p in PARTS if p['group']=='coupon'],az=-68,elev=45)
fig.text(.55,.27,'Three heat-set bores: 3.7 / 3.8 / 3.9 mm, left to right.',fontsize=10,color=INK)
fig.text(.55,.23,'The right-hand pad tests the bolt-head recess.',fontsize=10,color=MUTED)
fig.text(.06,.12,'Set inserts 0.2 mm below the post tops. Use M3 × 8 bolts without washers under their heads.',fontsize=11,color=INK)
fig.text(.06,.075,'Section is schematic; threads and knurls are simplified. Heat-set fit depends on the actual inserts, filament and printer.',fontsize=10,color=MUTED)
fig.savefig(ROOT/'fastener-detail.png',facecolor=BG,dpi=150)
plt.close(fig)

fig=plt.figure(figsize=(16,10),dpi=150,facecolor=BG)
fig.text(.055,.935,'DETACHABLE ZIP-TIE MOUNT',fontsize=25,fontweight='bold',color=INK)
fig.text(.055,.89,'Revision 3 / separate open frame that bolts to the underside of the sensor box',fontsize=12,color=MUTED)
fig.text(.945,.935,'170 × 110 × 11.2 mm',ha='right',fontsize=12,color=INK)
mounts=[p for p in PARTS if p['group']=='adapter']
ax=fig.add_axes([.02,.28,.68,.57],facecolor=BG)
draw_model(ax,mounts,az=-61,elev=38)
ax=fig.add_axes([.73,.48,.23,.28],facecolor=BG)
draw_model(ax,mounts,az=-61,elev=-48)
fig.text(.735,.43,'UNDERSIDE',fontsize=12,fontweight='bold',color=INK)
fig.text(.735,.40,'Four recessed M3 × 16 heads',fontsize=10,color=MUTED)
fig.text(.735,.37,'Frame face down on the print bed',fontsize=9,color=MUTED)
cards=[(.055,'EASY THREADING','Eight short 10 × 4 mm guide slots','Open center gives access to the ties'),(.365,'EITHER DIRECTION','Use two ties through paired guides','Flat ties up to 7.6 mm wide × 2 mm thick'),(.675,'DETACHABLE','Four extra M3 inserts in the box base','Four M3 × 16 socket-head cap bolts')]
for x,title,line1,line2 in cards:
    fig.patches.append(FancyBboxPatch((x,.13),.27,.105,boxstyle='round,pad=0.012,rounding_size=0.009',transform=fig.transFigure,facecolor='#e6ebe8',edgecolor='none'))
    fig.text(x+.012,.207,title,fontsize=9,fontweight='bold',color=TEAL)
    fig.text(x+.012,.176,line1,fontsize=10,color=INK)
    fig.text(x+.012,.151,line2,fontsize=9,color=MUTED)
fig.text(.055,.065,'Print the guide test first. Keep tie buckles outside the guide slots. Use the revision 3 base with the new underside insert pockets.',fontsize=10,color=MUTED)
fig.savefig(ROOT/'zip-tie-mount-preview.png',facecolor=BG,dpi=150)
plt.close(fig)

fig=plt.figure(figsize=(14,10),dpi=150,facecolor=BG)
fig.text(.06,.93,'ZIP-TIE MOUNT / ASSEMBLY',fontsize=24,fontweight='bold',color=INK)
fig.text(.06,.885,'Exploded view: the orange frame screws into four inserts in the box underside.',fontsize=11,color=MUTED)
exploded=[]
for p in PARTS:
    if p['group'] in ('base','reference','adapter'):
        q=dict(p)
        if p['group']!='adapter':
            q['vertices']=(np.asarray(p['vertices'])+np.array([0,0,24.])).tolist()
        exploded.append(q)
ax=fig.add_axes([.04,.13,.92,.69],facecolor=BG)
draw_model(ax,exploded,az=-61,elev=28)
for x,y in ((7,7),(163,7),(7,103),(163,103)):
    pp=project(np.array([[x,y,0],[x,y,24.]]),az=-61,elev=28)
    ax.plot(pp[:,0],pp[:,1],color=MUTED,lw=.75,ls=(0,(3,4)),alpha=.7)
fig.text(.06,.07,'Four M3 × 16 bolts enter from below. Insert choice: M3, 6 mm long, 4.2 mm knurl diameter. Mount adds 11.2 mm.',fontsize=10,color=MUTED)
fig.savefig(ROOT/'mount-assembly-preview.png',facecolor=BG,dpi=150)
plt.close(fig)
print('Rendered enclosure, rear, layout, lid-fastener and zip-tie mount previews.')
