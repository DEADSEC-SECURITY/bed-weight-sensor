"""Build an editable FreeCAD enclosure and validate its printable solids.

Run with FreeCAD's Python environment, or with the system Python if FreeCAD
is installed in /usr/lib/freecad/lib. No GUI or FreeCAD add-ons are required.
All dimensions are millimeters. See BUILD_NOTES.txt before printing.
"""
from pathlib import Path
import json
import math
import sys

if '/usr/lib/freecad/lib' not in sys.path:
    sys.path.insert(0, '/usr/lib/freecad/lib')
import FreeCAD as App
import Part
import MeshPart

ROOT = Path(__file__).resolve().parent
V = App.Vector
DOC_NAME = 'BedSensorEnclosure'
CFG = {
    'OuterWidth': 170.0, 'OuterDepth': 110.0, 'BaseHeight': 38.0,
    'Wall': 2.4, 'Floor': 2.4, 'CornerRadius': 5.0,
    'LidThickness': 5.2, 'LipHeight': 1.8, 'LipWall': 1.2,
    'LipClearance': 0.35, 'ConnectorDiameter': 16.4,
    'ConnectorPitch': 28.0, 'ConnectorZ': 19.0,
    'ConnectorRearClearance': 30.0,
    'ScrewInset': 7.0, 'BossRadius': 5.2,
    'InsertDiameter': 4.2, 'InsertLength': 6.0, 'InsertRecess': 0.2,
    'InsertBoreDiameter': 3.8, 'InsertPocketDepth': 6.8,
    'InsertEntryChamfer': 0.3, 'BoltReliefDiameter': 3.4,
    'BoltReliefDepth': 10.0, 'BoltLength': 8.0,
    'BoltHeadDiameter': 5.5, 'BoltHeadHeight': 3.0,
    'LidScrewDiameter': 3.4, 'HeadDiameter': 6.2, 'HeadRecessDepth': 3.2,
    'SaddleHeight': 8.0, 'SaddleWidth': 6.0,
    'TieWidth': 3.4, 'TieTunnelHeight': 2.2,
    'ESPBoardWidth': 25.4, 'ESPBoardLength': 48.26,
    'ESPAntennaOverhang': 5.4, 'ESPUSBOverhang': 3.0,
    'ESPOriginX': 118.0, 'ESPOriginY': 42.0,
    'HXBoardLength': 34.0, 'HXBoardWidth': 21.0,
    'HXOriginX': 18.0, 'HXOriginY': 44.0, 'HXSpacing': 48.0,
    'USBHoleWidth': 12.0, 'USBHoleHeight': 6.0,
    'USBHoleCenterX': 37.0, 'USBHoleCenterZ': 10.5,
    'USBPadWidth': 17.0, 'USBPadDepth': 22.0,
    'USBPadHeight': 4.8, 'USBBoardWidth': 12.0,
    'USBBoardDepth': 15.0, 'USBBoardThickness': 1.6,
    'USBCradleClearance': 0.4, 'USBCradleWall': 1.2,
    'USBCradleGuideHeight': 2.4, 'MountEarWidth': 22.0,
    'MountEarProjection': 10.0, 'MountHoleDiameter': 4.5,
    'AdapterThickness': 5.2, 'AdapterRimWidth': 14.0,
    'AdapterInnerRadius': 3.0, 'AdapterGuideWall': 2.0,
    'AdapterSlotWidth': 10.0, 'AdapterSlotHeight': 4.0,
    'AdapterRoofThickness': 2.0, 'AdapterBossRadius': 5.2,
    'AdapterBoltLength': 16.0, 'AdapterSlotRadius': 0.8,
}
cfg_file = ROOT / 'dimensions.json'
if cfg_file.exists():
    overrides = json.loads(cfg_file.read_text())
    unknown = set(overrides) - set(CFG)
    if unknown:
        raise ValueError(f'Unknown dimension names: {sorted(unknown)}')
    CFG.update(overrides)
else:
    cfg_file.write_text(json.dumps(CFG, indent=2) + '\n')

for k,v in CFG.items():
    if not isinstance(v,(int,float)) or v <= 0:
        raise ValueError(f'{k} must be a positive dimension')
if CFG['LidThickness']-CFG['HeadRecessDepth'] < 1.8:
    raise ValueError('Leave at least 1.8 mm beneath the screw head recess.')
if CFG['HeadRecessDepth'] < CFG['BoltHeadHeight']:
    raise ValueError('The screw heads must sit flush or below the lid exterior.')
if CFG['InsertPocketDepth'] < CFG['InsertLength']+CFG['InsertRecess']+0.4-1e-6:
    raise ValueError('The insert pocket needs free space below the insert.')
if DOC_NAME in App.listDocuments():
    raise RuntimeError('Close the existing BedSensorEnclosure document before rebuilding.')
doc = App.newDocument(DOC_NAME)
doc.Label = 'Bed sensor hub — revision 3, detachable zip-tie frame'
spec = doc.addObject('Spreadsheet::Sheet', 'Dimensions')
spec.Label = 'DIMENSIONS — editable millimeters'
spec.set('A1', 'BED SENSOR HUB / ZIP-TIE MOUNT R3')
spec.set('A2', 'Parameter'); spec.set('B2', 'Value (mm)')
for row,(key,value) in enumerate(CFG.items(),3):
    spec.set(f'A{row}',key)
    spec.set(f'B{row}',f'{value} mm')
    spec.setAlias(f'B{row}',key)
spec.setColumnWidth('A',230); spec.setColumnWidth('B',125)
spec.setStyle('A1:B2','bold','add')
spec.setBackground('A1:B2',(0.08,0.15,0.23))
spec.setForeground('A1:B2',(1.,1.,1.))

construction = doc.addObject('App::DocumentObjectGroup','Construction')
construction.Label = 'CONSTRUCTION — linked editable operations'
printables = doc.addObject('App::DocumentObjectGroup','PrintableParts')
printables.Label = 'PRINT THESE — base, lid and separate zip-tie mount'
references = doc.addObject('App::DocumentObjectGroup','ReferenceParts')
references.Label = 'REFERENCE ONLY — boards and connector envelopes'
checks = doc.addObject('App::FeaturePython','FitNotes')
checks.Label = 'FIT NOTES — check USB breakout and actual GX16'
checks.addProperty('App::PropertyString','Status','Fit').Status = 'Fit-check model; nominal USB PCB dimensions verified in listing. Confirm socket height, HX711 size and actual GX16 using coupon.'
checks.addProperty('App::PropertyString','ESPReference','Fit').ESPReference = 'ESP32-H2-DevKitM-1 / H2-MINI-1, based on photo and Espressif drawings.'
checks.addProperty('App::PropertyString','HXReference','Fit').HXReference = 'Two nominal 34 x 21 mm HX711 PCBs. No board-hole pattern assumed.'
checks.addProperty('App::PropertyString','USBReference','Fit').USBReference = 'Cermant B0CB395L99: 12 x 15 x 1.6 mm PCB per listing. Socket center height is an adjustable allowance.'
checks.addProperty('App::PropertyString','Fasteners','Assembly').Fasteners = '4 x M3 x 8 socket-head cap bolts; 4 x M3 inserts, 6 mm long / 4.2 mm knurl OD. Cylindrical 6.2 x 3.2 mm head recesses. No washers under recessed heads.'
checks.addProperty('App::PropertyString','InsertFit','Assembly').InsertFit = 'Starting heat-set bore 3.8 mm; 6.8 mm deep; 0.3 mm entry chamfer. Set inserts 0.2 mm below boss tops. Print 3.7 / 3.8 / 3.9 mm bore coupon first.'
checks.addProperty('App::PropertyString','WiringSpace','Assembly').WiringSpace = 'Front 30 mm reserved for GX16 rear terminals, insulation and bend space.'
checks.addProperty('App::PropertyString','Networking','Assembly').Networking = 'ESP32-H2 has no Wi-Fi; use a compatible Thread/Zigbee/BLE integration.'
checks.addProperty('App::PropertyString','BedFrameMount','Assembly').BedFrameMount = 'Separate open zip-tie frame. Four additional underside M3 x 6 x 4.2 inserts and four M3 x 16 cap bolts. Eight short 10 x 4 guide slots support two ties in either direction. Flat ties <= 7.6 wide / 2 thick; heads stay outside guides.'

def dim(s): return 'Dimensions.' + s
def expr(obj,prop,value):
    if isinstance(value,str): obj.setExpression(prop,value)
    else: setattr(obj,prop,value)
def finish(obj):
    construction.addObject(obj)
    if App.GuiUp: obj.ViewObject.Visibility = False
    return obj
def box(name,l,w,h,x=0,y=0,z=0):
    o=doc.addObject('Part::Box',name)
    for p,v in [('Length',l),('Width',w),('Height',h),('Placement.Base.x',x),('Placement.Base.y',y),('Placement.Base.z',z)]:
        expr(o,p,v)
    return finish(o)
def cyl(name,r,h,x=0,y=0,z=0,axis=None):
    o=doc.addObject('Part::Cylinder',name)
    expr(o,'Radius',r); expr(o,'Height',h)
    for p,v in [('Placement.Base.x',x),('Placement.Base.y',y),('Placement.Base.z',z)]: expr(o,p,v)
    if axis: o.Placement.Rotation=App.Rotation(V(0,0,1),V(*axis))
    return finish(o)
def cone(name,r1,r2,h,x,y,z):
    o=doc.addObject('Part::Cone',name)
    for p,v in [('Radius1',r1),('Radius2',r2),('Height',h),('Placement.Base.x',x),('Placement.Base.y',y),('Placement.Base.z',z)]: expr(o,p,v)
    return finish(o)
def fuse(name,objects):
    if len(objects)==1: return objects[0]
    o=doc.addObject('Part::MultiFuse',name); o.Shapes=objects; o.Refine=True
    return finish(o)
def cut(name,base,tool):
    o=doc.addObject('Part::Cut',name); o.Base=base; o.Tool=tool; o.Refine=True
    return finish(o)
def rounded(name,x,y,z,l,w,h,r):
    # Circular-corner rectangle with four real circular arcs and flat floor.
    a=box(name+'WebX',f'({l})-2*({r})',w,h,f'({x})+({r})',y,z)
    b=box(name+'WebY',l,f'({w})-2*({r})',h,x,f'({y})+({r})',z)
    pieces=[a,b]
    for i,(px,py) in enumerate([(f'({x})+({r})',f'({y})+({r})'),(f'({x})+({l})-({r})',f'({y})+({r})'),(f'({x})+({r})',f'({y})+({w})-({r})'),(f'({x})+({l})-({r})',f'({y})+({w})-({r})')]):
        pieces.append(cyl(name+f'Corner{i}',r,h,px,py,z))
    return fuse(name,pieces)

W=dim('OuterWidth'); D=dim('OuterDepth'); H=dim('BaseHeight')
T=dim('Wall'); F=dim('Floor'); R=dim('CornerRadius')
outer=rounded('OuterShell','0 mm','0 mm','0 mm',W,D,H,R)
inner=rounded('InteriorVoid',T,T,F,f'{W}-2*{T}',f'{D}-2*{T}',f'{H}+1 mm',f'{R}-{T}')
shell=cut('OpenBox',outer,inner)
boss_xy=[(dim('ScrewInset'),dim('ScrewInset')),(f'{W}-Dimensions.ScrewInset',dim('ScrewInset')),(dim('ScrewInset'),f'{D}-Dimensions.ScrewInset'),(f'{W}-Dimensions.ScrewInset',f'{D}-Dimensions.ScrewInset')]
bosses=[cyl(f'LidBoss{i+1}',dim('BossRadius'),f'{H}-{F}',x,y,F) for i,(x,y) in enumerate(boss_xy)]

saddles=[]
def saddle(name,x,y,l,w,direction):
    for i,t in enumerate((0.25,0.75)):
        if direction=='Y':
            # The middle bridge supports the bare underside of the PCB;
            # recesses below BOTH header rows preserve the full 7 mm pin space.
            sx=f'({x})-4 mm'; sy=f'({y})+({l})*{t}-Dimensions.SaddleWidth/2'
            bar=box(name+f'Rail{i}',f'({w})+8 mm',dim('SaddleWidth'),dim('SaddleHeight'),sx,sy,F)
            header_tools=[]
            for j,hx in enumerate((f'({x})-0.2 mm',f'({x})+({w})-3.2 mm')):
                header_tools.append(box(name+f'HeaderRelief{i}_{j}','3.4 mm',f'Dimensions.SaddleWidth+2 mm','7.3 mm',hx,f'({sy})-1 mm',f'{F}+Dimensions.SaddleHeight-7.2 mm'))
            bar=cut(name+f'RailWithPinClearance{i}',bar,fuse(name+f'PinReliefTools{i}',header_tools))
            tunnel=box(name+f'TieTunnel{i}',f'({w})+10 mm',dim('TieWidth'),dim('TieTunnelHeight'),f'({x})-5 mm',f'({y})+({l})*{t}-Dimensions.TieWidth/2',f'{F}+2 mm')
        else:
            sx=f'({x})+({l})*{t}-Dimensions.SaddleWidth/2'; sy=f'({y})-4 mm'
            bar=box(name+f'Rail{i}',dim('SaddleWidth'),f'({w})+8 mm',dim('SaddleHeight'),sx,sy,F)
            tunnel=box(name+f'TieTunnel{i}',dim('TieWidth'),f'({w})+10 mm',dim('TieTunnelHeight'),f'({x})+({l})*{t}-Dimensions.TieWidth/2',f'({y})-5 mm',f'{F}+2 mm')
        saddles.append(cut(name+f'OpenRail{i}',bar,tunnel))
saddle('ESP',dim('ESPOriginX'),dim('ESPOriginY'),dim('ESPBoardLength'),dim('ESPBoardWidth'),'Y')
for i in range(2):
    saddle(f'HX{i+1}',f'Dimensions.HXOriginX+{i}*Dimensions.HXSpacing',dim('HXOriginY'),dim('HXBoardLength'),dim('HXBoardWidth'),'X')

usbpad=box('USBBreakoutMountingPad',dim('USBPadWidth'),dim('USBPadDepth'),dim('USBPadHeight'),f'Dimensions.USBHoleCenterX-Dimensions.USBPadWidth/2',f'{D}-{T}-Dimensions.USBPadDepth',F)
# One transverse tunnel accepts a nylon tie across the bare PCB behind the
# socket. The two side guides and rear stop take plug-in forces.
usbchannels=[]
usbchannels.append(box('USBPadTieTunnel',f'Dimensions.USBPadWidth+2 mm',dim('TieWidth'),dim('TieTunnelHeight'),f'Dimensions.USBHoleCenterX-Dimensions.USBPadWidth/2-1 mm',f'{D}-{T}-Dimensions.USBBoardDepth+5 mm-Dimensions.TieWidth/2',f'{F}+1.0 mm'))
usbpad=cut('USBPadWithTieTunnels',usbpad,fuse('USBPadTunnelTools',usbchannels))
usb_guides=[]
for i,x in enumerate((f'Dimensions.USBHoleCenterX-Dimensions.USBBoardWidth/2-Dimensions.USBCradleClearance-Dimensions.USBCradleWall',f'Dimensions.USBHoleCenterX+Dimensions.USBBoardWidth/2+Dimensions.USBCradleClearance')):
    usb_guides.append(box(f'USBCradleSide{i}',dim('USBCradleWall'),f'Dimensions.USBBoardDepth+Dimensions.USBCradleClearance',dim('USBCradleGuideHeight'),x,f'{D}-{T}-Dimensions.USBBoardDepth-Dimensions.USBCradleClearance',f'{F}+Dimensions.USBPadHeight'))
usb_guides.append(box('USBCradleRearStop',f'Dimensions.USBBoardWidth+2*(Dimensions.USBCradleClearance+Dimensions.USBCradleWall)',dim('USBCradleWall'),dim('USBCradleGuideHeight'),f'Dimensions.USBHoleCenterX-Dimensions.USBBoardWidth/2-Dimensions.USBCradleClearance-Dimensions.USBCradleWall',f'{D}-{T}-Dimensions.USBBoardDepth-Dimensions.USBCradleClearance-Dimensions.USBCradleWall',f'{F}+Dimensions.USBPadHeight'))

ears=[]
for i,(x,y) in enumerate([('42 mm','-8 mm'),(f'{W}-64 mm',f'{D}-2 mm')]):
    ears.append(rounded(f'MountEar{i}',x,y,'0 mm',dim('MountEarWidth'),'10 mm',F,'3 mm'))

additions=fuse('BaseWithSupports',[shell]+bosses+saddles+[usbpad]+usb_guides+ears)
holes=[]
for i in range(5):
    x=f'{W}/2+({i}-2)*Dimensions.ConnectorPitch'
    holes.append(cyl(f'GX16Port{i+1}',f'Dimensions.ConnectorDiameter/2',f'{T}+2 mm',x,'-1 mm',dim('ConnectorZ'),(0,1,0)))
for i,(x,y) in enumerate(boss_xy):
    holes.append(cyl(f'InsertPocket{i+1}',f'Dimensions.InsertBoreDiameter/2',f'Dimensions.InsertPocketDepth+1 mm',x,y,f'{H}-Dimensions.InsertPocketDepth'))
    holes.append(cone(f'InsertEntry{i+1}',f'Dimensions.InsertBoreDiameter/2',f'Dimensions.InsertBoreDiameter/2+Dimensions.InsertEntryChamfer',dim('InsertEntryChamfer'),x,y,f'{H}-Dimensions.InsertEntryChamfer'))
    holes.append(cyl(f'BoltEndRelief{i+1}',f'Dimensions.BoltReliefDiameter/2',f'Dimensions.BoltReliefDepth+1 mm',x,y,f'{H}-Dimensions.BoltReliefDepth'))
    # Separate, bottom-facing insert pockets reuse the strong corner posts.
    # A solid section remains between the lid and underside fasteners.
    holes.append(cyl(f'UndersideInsertPocket{i+1}',f'Dimensions.InsertBoreDiameter/2',f'Dimensions.InsertPocketDepth+1 mm',x,y,'-1 mm'))
    holes.append(cone(f'UndersideInsertEntry{i+1}',f'Dimensions.InsertBoreDiameter/2+Dimensions.InsertEntryChamfer',f'Dimensions.InsertBoreDiameter/2',dim('InsertEntryChamfer'),x,y,'0 mm'))
    holes.append(cyl(f'UndersideBoltRelief{i+1}',f'Dimensions.BoltReliefDiameter/2',f'Dimensions.BoltReliefDepth+1 mm',x,y,'-1 mm'))
holes.append(box('USBTypeCOpening',dim('USBHoleWidth'),f'{T}+2 mm',dim('USBHoleHeight'),f'Dimensions.USBHoleCenterX-Dimensions.USBHoleWidth/2',f'{D}-{T}-1 mm',f'Dimensions.USBHoleCenterZ-Dimensions.USBHoleHeight/2'))
holes.append(box('USBPlugShoulderRelief','18 mm','1.3 mm','10 mm',f'Dimensions.USBHoleCenterX-9 mm',f'{D}-1.2 mm',f'Dimensions.USBHoleCenterZ-5 mm'))
for i,(x,y) in enumerate([('53 mm','-3 mm'),(f'{W}-53 mm',f'{D}+3 mm')]):
    holes.append(cyl(f'EarFastener{i}',f'Dimensions.MountHoleDiameter/2',f'{F}+2 mm',x,y,'-1 mm'))
base=cut('BaseMachined',additions,fuse('BaseHoleTools',holes))

lidplate=rounded('LidPlate','0 mm','0 mm',H,W,D,dim('LidThickness'),R)
lip_outer=rounded('LidLipOuter',f'{T}+Dimensions.LipClearance',f'{T}+Dimensions.LipClearance',f'{H}-Dimensions.LipHeight',f'{W}-2*({T}+Dimensions.LipClearance)',f'{D}-2*({T}+Dimensions.LipClearance)',f'Dimensions.LipHeight+0.1 mm',f'{R}-{T}-Dimensions.LipClearance')
lip_inner=rounded('LidLipInner',f'{T}+Dimensions.LipClearance+Dimensions.LipWall',f'{T}+Dimensions.LipClearance+Dimensions.LipWall',f'{H}-Dimensions.LipHeight-1 mm',f'{W}-2*({T}+Dimensions.LipClearance+Dimensions.LipWall)',f'{D}-2*({T}+Dimensions.LipClearance+Dimensions.LipWall)',f'Dimensions.LipHeight+2 mm',f'{R}-{T}-Dimensions.LipClearance-Dimensions.LipWall')
lip=cut('LidLocatingLip',lip_outer,lip_inner)
lip_notches=[cyl(f'LipBossClearance{i}',f'Dimensions.BossRadius+0.4 mm',f'Dimensions.LipHeight+2 mm',x,y,f'{H}-Dimensions.LipHeight-1 mm') for i,(x,y) in enumerate(boss_xy)]
lip=cut('LidLipWithCornerReliefs',lip,fuse('LipNotches',lip_notches))
lid=fuse('LidBlank',[lidplate,lip])
lidholes=[]
for i,(x,y) in enumerate(boss_xy):
    lidholes.append(cyl(f'LidClearance{i}',f'Dimensions.LidScrewDiameter/2',f'Dimensions.LidThickness+2 mm',x,y,f'{H}-1 mm'))
    lidholes.append(cyl(f'LidHeadCounterbore{i}',f'Dimensions.HeadDiameter/2',f'Dimensions.HeadRecessDepth+1 mm',x,y,f'{H}+Dimensions.LidThickness-Dimensions.HeadRecessDepth'))
lid=cut('LidMachined',lid,fuse('LidScrewTools',lidholes))

# Separate, open mounting frame. It is constructed flat on Z=0 for printing,
# then positioned under the case as a linked compound for the assembly.
AT=dim('AdapterThickness'); AR=dim('AdapterRimWidth')
AGH='Dimensions.AdapterSlotHeight+Dimensions.AdapterRoofThickness'
AH=f'{AT}+{AGH}'
adapter_outer=rounded('AdapterOuter','0 mm','0 mm','0 mm',W,D,AT,R)
adapter_void=rounded('AdapterOpenCenter',AR,AR,'-1 mm',f'{W}-2*{AR}',f'{D}-2*{AR}',f'{AT}+2 mm',dim('AdapterInnerRadius'))
adapter_rim=cut('AdapterOpenRim',adapter_outer,adapter_void)
adapter_pads=[cyl(f'AdapterScrewSpacer{i+1}',dim('AdapterBossRadius'),AGH,x,y,AT) for i,(x,y) in enumerate(boss_xy)]
adapter_guides=[]; adapter_paths=[]
def tie_slot_tool(name,axis,cross,start,length):
    sw=dim('AdapterSlotWidth'); sh=dim('AdapterSlotHeight'); sr=dim('AdapterSlotRadius')
    if axis=='Y':
        pieces=[box(name+'Web1',f'{sw}-2*{sr}',length,sh,f'({cross})-{sw}/2+{sr}',start,AT),box(name+'Web2',sw,length,f'{sh}-2*{sr}',f'({cross})-{sw}/2',start,f'{AT}+{sr}')]
        for j,(u,z) in enumerate([(f'({cross})-{sw}/2+{sr}',f'{AT}+{sr}'),(f'({cross})+{sw}/2-{sr}',f'{AT}+{sr}'),(f'({cross})-{sw}/2+{sr}',f'{AT}+{sh}-{sr}'),(f'({cross})+{sw}/2-{sr}',f'{AT}+{sh}-{sr}')]):
            pieces.append(cyl(name+f'Corner{j}',sr,length,u,start,z,(0,1,0)))
    else:
        pieces=[box(name+'Web1',length,f'{sw}-2*{sr}',sh,start,f'({cross})-{sw}/2+{sr}',AT),box(name+'Web2',length,sw,f'{sh}-2*{sr}',start,f'({cross})-{sw}/2',f'{AT}+{sr}')]
        for j,(u,z) in enumerate([(f'({cross})-{sw}/2+{sr}',f'{AT}+{sr}'),(f'({cross})+{sw}/2-{sr}',f'{AT}+{sr}'),(f'({cross})-{sw}/2+{sr}',f'{AT}+{sh}-{sr}'),(f'({cross})+{sw}/2-{sr}',f'{AT}+{sh}-{sr}')]):
            pieces.append(cyl(name+f'Corner{j}',sr,length,start,u,z,(1,0,0)))
    return fuse(name,pieces)
gw='Dimensions.AdapterSlotWidth+2*Dimensions.AdapterGuideWall'
for axis,stations in [('Y',[f'{W}/2-35 mm',f'{W}/2+35 mm']),('X',[f'{D}/2-20 mm',f'{D}/2+20 mm'])]:
    for station_no,cross in enumerate(stations):
        for end in range(2):
            start='0 mm' if end==0 else f'{D if axis=="Y" else W}-{AR}'
            name=f'AdapterGuide{axis}{station_no}{end}'
            if axis=='Y':
                body=rounded(name+'Body',f'({cross})-({gw})/2',start,AT,gw,AR,AGH,'1.2 mm')
            else:
                body=rounded(name+'Body',start,f'({cross})-({gw})/2',AT,AR,gw,AGH,'1.2 mm')
            tool=tie_slot_tool(name+'Tunnel',axis,cross,f'({start})-1 mm',f'{AR}+2 mm')
            adapter_guides.append(cut(name,body,tool))
adapter_blank=fuse('AdapterWithGuides',[adapter_rim]+adapter_pads+adapter_guides)
adapter_holes=[]
for i,(x,y) in enumerate(boss_xy):
    adapter_holes.append(cyl(f'AdapterBoltClearance{i+1}',f'Dimensions.LidScrewDiameter/2',f'{AH}+2 mm',x,y,'-1 mm'))
    adapter_holes.append(cyl(f'AdapterHeadCounterbore{i+1}',f'Dimensions.HeadDiameter/2',f'Dimensions.HeadRecessDepth+1 mm',x,y,'-1 mm'))
adapter=cut('AdapterMachined',adapter_blank,fuse('AdapterBoltTools',adapter_holes))
doc.recompute()

# Recessed labels stay within the nominal case envelope. Text geometry is
# static, while the mounting and fit-critical geometry above is expression driven.
font=Path('/usr/share/fonts/Adwaita/AdwaitaSans-Regular.ttf')
if not font.exists():
    font=next(Path('/usr/share/fonts').rglob('*.ttf'))
def text_shape(text,size):
    chars=Part.makeWireString(text,str(font.parent)+'/',font.name,size,0)
    faces=[]
    for char in chars:
        if char:
            faces.append(Part.makeFace(char,'Part::FaceMakerBullseye'))
    return Part.makeCompound(faces)
labeltools=[]
for i in range(5):
    face=text_shape(str(i+1),3.6)
    face.translate(V(-face.BoundBox.Center.x,0,0))
    solid=face.extrude(V(0,0,.55))
    solid.rotate(V(0,0,0),V(1,0,0),90)
    solid.translate(V(CFG['OuterWidth']/2+(i-2)*CFG['ConnectorPitch'],.5,31.5))
    labeltools.append(solid)
label_obj=doc.addObject('Part::Feature','FrontNumberTools'); label_obj.Shape=Part.makeCompound(labeltools); finish(label_obj)
base_final=cut('Base',base,label_obj); base_final.Label='BASE — print flat, open side up'
# Keep the lid's broad exterior uninterrupted for a clean first layer.
lid_final=doc.addObject('Part::Compound','Lid'); lid_final.Links=[lid]
finish(lid_final); lid_final.Label='LID — print exterior face down'
for obj in (base_final,lid_final):
    construction.removeObject(obj); printables.addObject(obj)
adapter_final=doc.addObject('Part::Compound','ZipTieAdapter'); adapter_final.Links=[adapter]
expr(adapter_final,'Placement.Base.z',f'-({AH})')
finish(adapter_final); construction.removeObject(adapter_final); printables.addObject(adapter_final)
adapter_final.Label='ZIP-TIE MOUNT — separate part, print flat with guides up'

def ref(name,label,shape,color):
    o=doc.addObject('Part::Feature',name); o.Label=label; o.Shape=shape
    o.addProperty('App::PropertyString','Purpose','Reference').Purpose='REFERENCE ONLY: never include in STL prints.'
    o.addProperty('App::PropertyString','DisplayColor','Reference').DisplayColor=json.dumps(color)
    references.addObject(o)
    if App.GuiUp:
        o.ViewObject.ShapeColor=color; o.ViewObject.Visibility=True
    return o
for i,(x,y) in enumerate([(CFG['ScrewInset'],CFG['ScrewInset']),(CFG['OuterWidth']-CFG['ScrewInset'],CFG['ScrewInset']),(CFG['ScrewInset'],CFG['OuterDepth']-CFG['ScrewInset']),(CFG['OuterWidth']-CFG['ScrewInset'],CFG['OuterDepth']-CFG['ScrewInset'])]):
    bottom=CFG['BaseHeight']-CFG['InsertRecess']-CFG['InsertLength']
    insert=Part.makeCylinder(CFG['InsertDiameter']/2,CFG['InsertLength'],V(x,y,bottom))
    insert=insert.cut(Part.makeCylinder(1.5,CFG['InsertLength']+2,V(x,y,bottom-1)))
    ref(f'BrassInsert{i+1}',f'REF — M3 x 6 x 4.2 brass insert {i+1}',insert,(.78,.58,.20))
    lower=Part.makeCylinder(CFG['InsertDiameter']/2,CFG['InsertLength'],V(x,y,CFG['InsertRecess']))
    lower=lower.cut(Part.makeCylinder(1.5,CFG['InsertLength']+2,V(x,y,CFG['InsertRecess']-1)))
    ref(f'UndersideBrassInsert{i+1}',f'REF — underside M3 brass insert {i+1}',lower,(.78,.58,.20))
pcbz=CFG['Floor']+CFG['SaddleHeight']
esp_x,esp_y=CFG['ESPOriginX'],CFG['ESPOriginY']
esp_pcb=Part.makeBox(CFG['ESPBoardWidth'],CFG['ESPBoardLength'],1.6,V(esp_x,esp_y,pcbz))
esp_pcb=esp_pcb.fuse(Part.makeBox(13.2,CFG['ESPAntennaOverhang'],1.6,V(esp_x+(CFG['ESPBoardWidth']-13.2)/2,esp_y+CFG['ESPBoardLength'],pcbz)))
esp_ref=ref('ESPBoard','REF — ESP32-H2 development PCB',esp_pcb,(.10,.15,.18))
ref('ESPShield','REF — radio shield and components',Part.makeBox(13.2,13.,2.4,V(esp_x+6.1,esp_y+CFG['ESPBoardLength']-13.,pcbz+1.6)),(.62,.66,.68))
ref('ESPHeaders','REF — underside header-pin clearance',Part.makeCompound([Part.makeBox(2.,38.,7.,V(esp_x+.3,esp_y+3.,pcbz-7.)),Part.makeBox(2.,38.,7.,V(esp_x+CFG['ESPBoardWidth']-2.3,esp_y+3.,pcbz-7.))]),(.75,.58,.21))
ref('ESPDualUSB','REF — two onboard USB-C sockets',Part.makeCompound([Part.makeBox(9.,8.,3.2,V(esp_x+0.9,esp_y-CFG['ESPUSBOverhang'],pcbz+1.6)),Part.makeBox(9.,8.,3.2,V(esp_x+15.5,esp_y-CFG['ESPUSBOverhang'],pcbz+1.6))]),(.65,.69,.71))
hx_refs=[]
for i in range(2):
    x=CFG['HXOriginX']+i*CFG['HXSpacing']; y=CFG['HXOriginY']
    hx_refs.append(ref(f'HXBoard{i+1}',f'REF — HX711 {i+1}, nominal 34 x 21 mm',Part.makeBox(CFG['HXBoardLength'],CFG['HXBoardWidth'],1.6,V(x,y,pcbz)),(.12,.42,.30)))
    ref(f'HXChip{i+1}',f'REF — HX711 {i+1} components',Part.makeBox(10.,7.,2.0,V(x+12,y+7,pcbz+1.6)),(.13,.15,.17))
for i in range(5):
    x=CFG['OuterWidth']/2+(i-2)*CFG['ConnectorPitch']; z=CFG['ConnectorZ']
    plug=Part.makeCylinder(8.,18.,V(x,-8,z),V(0,1,0))
    plug=plug.fuse(Part.makeCylinder(9.4,2.2,V(x,-2.2,z),V(0,1,0)))
    nut=Part.makeCylinder(10.5,3.,V(x,CFG['Wall'],z),V(0,1,0))
    plug=plug.fuse(nut)
    ref(f'GX16Reference{i+1}',f'REF — GX16 {i+1}, generic envelope',plug,(.62,.65,.69))
    ref(f'GX16Insulator{i+1}',f'REF — GX16 {i+1} face',Part.makeCylinder(6.6,.8,V(x,-8.5,z),V(0,1,0)),(.13,.15,.17))
    pins=[Part.makeCylinder(.65,3.,V(x+dx,-10.8,z+dz),V(0,1,0)) for dx,dz in ((-2.3,-2.3),(2.3,-2.3),(-2.3,2.3),(2.3,2.3))]
    ref(f'GX16Pins{i+1}',f'REF — connector {i+1} contacts',Part.makeCompound(pins),(.79,.65,.32))
usb_ref=ref('USBPowerPCB','REF — Cermant USB-C breakout, 12 x 15 x 1.6 mm',Part.makeBox(CFG['USBBoardWidth'],CFG['USBBoardDepth'],CFG['USBBoardThickness'],V(CFG['USBHoleCenterX']-CFG['USBBoardWidth']/2,CFG['OuterDepth']-CFG['Wall']-CFG['USBBoardDepth'],CFG['Floor']+CFG['USBPadHeight'])),(.13,.42,.32))
ref('USBPowerSocket','REF — USB-C receptacle, placeholder',Part.makeBox(9.,7.,3.2,V(CFG['USBHoleCenterX']-4.5,CFG['OuterDepth']-7.,CFG['USBHoleCenterZ']-1.6)),(.64,.69,.71))

doc.recompute()
for obj in construction.Group:
    if App.GuiUp: obj.ViewObject.Visibility=False
if App.GuiUp:
    base_final.ViewObject.ShapeColor=(.17,.29,.38)
    lid_final.ViewObject.ShapeColor=(.17,.29,.38)
    adapter_final.ViewObject.ShapeColor=(.75,.47,.16)
    base_final.ViewObject.Visibility=True
    lid_final.ViewObject.Visibility=False
    adapter_final.ViewObject.Visibility=True
    App.Gui.activeDocument().activeView().viewAxonometric()
    App.Gui.activeDocument().activeView().fitAll()

def inspect_shape(name,shape):
    result={'valid':bool(shape.isValid()),'closed':bool(shape.isClosed()),'solids':len(shape.Solids),'volume_mm3':round(shape.Volume,2),'bbox_mm':[round(v,3) for v in (shape.BoundBox.XLength,shape.BoundBox.YLength,shape.BoundBox.ZLength)]}
    assert result['valid'] and result['closed'] and result['solids']==1, (name,result)
    return result

report={'revision':'zip-tie-mount-r3','units':'mm','parts':{},'fit_assumptions':{'esp_pcb':'25.4 x 48.26 plus 5.4 antenna / 3 USB overhang allowances','hx711_pcb':'nominal 34 x 21; not yet measured','usb_breakout':'Cermant B0CB395L99 listing: PCB 12 x 15 x 1.6; socket height allowance; opening 12 x 6, center Z 10.5','gx16':'16.4 hole; check actual thread, flange, nut and rear length','fasteners':'User order: Fgruh M3 socket cap bolts; FFVRVSS B0FWCHPY4F size chart shows 6 mm long / 4.2 mm OD M3 inserts. Nominal cap head 5.5 x 3 mm. Verify bore with heat-set coupon.','mount_ties':'Flat cable-tie strip up to 7.6 wide x 2 thick. Buckles remain outside the guide slots. Frame profile and tie length are not specified.'},'checks':{}}
base_shape=base_final.Shape.copy()
lid_shape=lid_final.Shape.copy()
adapter_shape=adapter_final.Shape.copy()
adapter_height=CFG['AdapterThickness']+CFG['AdapterSlotHeight']+CFG['AdapterRoofThickness']
report['parts']['base']=inspect_shape('base',base_shape)
report['parts']['lid']=inspect_shape('lid',lid_shape)
report['parts']['zip_tie_mount']=inspect_shape('zip_tie_mount',adapter_shape)
assert base_shape.common(lid_shape).Volume < 1.e-5
report['checks']['assembled_base_lid_intersection_mm3']=round(base_shape.common(lid_shape).Volume,8)
for o in [esp_ref,doc.getObject('ESPHeaders'),doc.getObject('ESPDualUSB')]+hx_refs+[usb_ref,doc.getObject('USBPowerSocket')]:
    vol=base_shape.common(o.Shape).Volume
    assert vol<1.e-5,(o.Name,vol)
    report['checks'][o.Name+'_case_intersection_mm3']=round(vol,8)
assert (CFG['OuterWidth']-4*CFG['ConnectorPitch'])/2>CFG['BossRadius']+CFG['ScrewInset']+CFG['ConnectorDiameter']/2
report['checks']['connector_pitch_mm']=CFG['ConnectorPitch']
report['checks']['nut_clearance_between_21mm_envelopes_mm']=CFG['ConnectorPitch']-21.
report['checks']['maximum_modelled_electronics_height_mm']=pcbz+1.6+7.
report['checks']['lid_underside_mm']=CFG['BaseHeight']-CFG['LipHeight']
web=CFG['LidThickness']-CFG['HeadRecessDepth']
insert_top=CFG['BaseHeight']-CFG['InsertRecess']
insert_bottom=insert_top-CFG['InsertLength']
head_bottom=CFG['BaseHeight']+web
bolt_tip=head_bottom-CFG['BoltLength']
engagement=insert_top-max(insert_bottom,bolt_tip)
assert engagement >= 5.0 and bolt_tip >= insert_bottom+0.1
assert CFG['BossRadius']-CFG['InsertDiameter']/2 >= 3.0
head_clearance=CFG['HeadRecessDepth']-CFG['BoltHeadHeight']
assert head_clearance >= 0.1
for i,(x,y) in enumerate([(CFG['ScrewInset'],CFG['ScrewInset']),(CFG['OuterWidth']-CFG['ScrewInset'],CFG['ScrewInset']),(CFG['ScrewInset'],CFG['OuterDepth']-CFG['ScrewInset']),(CFG['OuterWidth']-CFG['ScrewInset'],CFG['OuterDepth']-CFG['ScrewInset'])]):
    bolt=Part.makeCylinder(1.5,CFG['BoltLength'],V(x,y,bolt_tip))
    bolt=bolt.fuse(Part.makeCylinder(CFG['BoltHeadDiameter']/2,CFG['BoltHeadHeight'],V(x,y,head_bottom)))
    overlap=bolt.common(base_shape.fuse(lid_shape)).Volume
    assert overlap<1e-5,('bolt-case collision',i,overlap)
report['checks']['fastener_stack']={'bolt':'M3 x 8 socket-head cap','insert':'M3 x 6 long x 4.2 knurl OD','bore_diameter_mm':CFG['InsertBoreDiameter'],'insert_pocket_depth_mm':CFG['InsertPocketDepth'],'insert_recess_below_boss_mm':CFG['InsertRecess'],'thread_overlap_mm':round(engagement,3),'bolt_tip_above_insert_bottom_mm':round(bolt_tip-insert_bottom,3),'head_below_lid_surface_mm':round(head_clearance,3),'lid_material_under_head_mm':round(web,3),'boss_wall_outside_brass_mm':round(CFG['BossRadius']-CFG['InsertDiameter']/2,3),'bolt_case_intersections_mm3':0.0,'washers_under_heads':False}

assert adapter_shape.common(base_shape).Volume<1e-5
assert adapter_shape.common(lid_shape).Volume<1e-5
assert abs(adapter_shape.BoundBox.ZMax)<1e-6
assert CFG['BaseHeight']-2*CFG['BoltReliefDepth'] >= 12.0
mount_seat=-adapter_height+CFG['HeadRecessDepth']
mount_tip=mount_seat+CFG['AdapterBoltLength']
mount_insert_start=CFG['InsertRecess']
mount_insert_end=mount_insert_start+CFG['InsertLength']
mount_engagement=min(mount_tip,mount_insert_end)-mount_insert_start
assert mount_engagement>=5.0 and CFG['BoltReliefDepth']-mount_tip>=1.0
for i,(x,y) in enumerate([(CFG['ScrewInset'],CFG['ScrewInset']),(CFG['OuterWidth']-CFG['ScrewInset'],CFG['ScrewInset']),(CFG['ScrewInset'],CFG['OuterDepth']-CFG['ScrewInset']),(CFG['OuterWidth']-CFG['ScrewInset'],CFG['OuterDepth']-CFG['ScrewInset'])]):
    bolt=Part.makeCylinder(1.5,CFG['AdapterBoltLength'],V(x,y,mount_seat))
    bolt=bolt.fuse(Part.makeCylinder(CFG['BoltHeadDiameter']/2,CFG['BoltHeadHeight'],V(x,y,mount_seat-CFG['BoltHeadHeight'])))
    assert bolt.common(base_shape.fuse(adapter_shape)).Volume<1e-5,('mount bolt collision',i)
path_clearances=[]
gauge_z=-adapter_height+CFG['AdapterThickness']+(CFG['AdapterSlotHeight']-2.)/2
for axis,stations in [('Y',[CFG['OuterWidth']/2-35.,CFG['OuterWidth']/2+35.]),('X',[CFG['OuterDepth']/2-20.,CFG['OuterDepth']/2+20.])]:
    for cross in stations:
        if axis=='Y':
            strip=Part.makeBox(7.6,CFG['OuterDepth']+4.,2.,V(cross-3.8,-2.,gauge_z))
        else:
            strip=Part.makeBox(CFG['OuterWidth']+4.,7.6,2.,V(-2.,cross-3.8,gauge_z))
        overlap=strip.common(base_shape.fuse(adapter_shape)).Volume
        assert overlap<1e-5,('tie path collision',axis,cross,overlap)
        path_clearances.append({'axis':axis,'station_mm':cross,'strip_mm':[7.6,2.0],'interference_mm3':round(overlap,8)})
report['checks']['zip_tie_mount']={'separate_part':True,'assembled_base_adapter_intersection_mm3':0.0,'mount_bolt':'4 x M3 x 16 socket cap','additional_inserts':'4 x M3 x 6 long x 4.2 OD, inserted from the underside','fastener_spacing_mm':[CFG['OuterWidth']-2*CFG['ScrewInset'],CFG['OuterDepth']-2*CFG['ScrewInset']],'adapter_height_mm':round(adapter_height,3),'total_case_with_adapter_height_mm':round(CFG['BaseHeight']+CFG['LidThickness']+adapter_height,3),'slot_count':8,'slot_width_height_mm':[CFG['AdapterSlotWidth'],CFG['AdapterSlotHeight']],'guide_throat_length_mm':CFG['AdapterRimWidth'],'mount_thread_overlap_mm':round(mount_engagement,3),'bolt_tip_clearance_mm':round(CFG['BoltReliefDepth']-mount_tip,3),'solid_between_top_bottom_bolt_reliefs_mm':round(CFG['BaseHeight']-2*CFG['BoltReliefDepth'],3),'tie_paths':path_clearances}

mesh_outputs={}
for name,shape in [('base',base_shape),('lid',lid_shape),('zip_tie_mount',adapter_shape)]:
    printable=shape.copy()
    if name=='lid':
        printable.rotate(V(0,0,0),V(1,0,0),180)
        printable.translate(V(0,CFG['OuterDepth'],CFG['BaseHeight']+CFG['LidThickness']))
    elif name=='zip_tie_mount':
        printable.translate(V(0,0,adapter_height))
    mesh=MeshPart.meshFromShape(Shape=printable,LinearDeflection=.08,AngularDeflection=.15,Relative=False)
    assert mesh.isSolid(),f'{name} mesh is not watertight'
    assert not mesh.hasNonManifolds(),f'{name} has non-manifold mesh edges'
    assert not mesh.hasSelfIntersections(),f'{name} has intersecting mesh triangles'
    filename=ROOT/('bed-frame-zip-tie-mount.stl' if name=='zip_tie_mount' else f'bed-sensor-{name}.stl')
    mesh.write(str(filename))
    mesh_outputs[name]={'facets':mesh.CountFacets,'watertight':mesh.isSolid(),'non_manifold':mesh.hasNonManifolds(),'self_intersections':mesh.hasSelfIntersections(),'print_bbox_mm':report['parts'][name]['bbox_mm']}
report['stl_checks']=mesh_outputs

# A small coupon lets the actual connectors/USB breakout be checked before
# spending filament on the whole enclosure. Print on its back, ports upward.
coupon=Part.makeBox(76.,24.,CFG['Wall'])
for x,d in [(14.,16.2),(38.,16.4)]:
    coupon=coupon.cut(Part.makeCylinder(d/2,CFG['Wall']+2,V(x,12,-1)))
coupon=coupon.cut(Part.makeBox(CFG['USBHoleWidth'],CFG['USBHoleHeight'],CFG['Wall']+2,V(56.,9.,-1)))
mesh=MeshPart.meshFromShape(Shape=coupon,LinearDeflection=.06,AngularDeflection=.12,Relative=False)
assert coupon.isValid() and mesh.isSolid()
mesh.write(str(ROOT/'connector-usbc-fit-coupon.stl'))
coupon.exportStep(str(ROOT/'connector-usbc-fit-coupon.step'))
report['fit_coupon']={'gx16_holes_left_to_right_mm':[16.2,16.4],'usb_opening_mm':[CFG['USBHoleWidth'],CFG['USBHoleHeight']]}

# One connected test piece: three upright bosses, then a lid recess sample.
# The M3 bore trial diameters run 3.7 / 3.8 / 3.9 from left to right.
hardware_coupon=Part.makeBox(80.,24.,2.)
for x,d in ((12.,3.7),(29.,3.8),(46.,3.9)):
    post=Part.makeCylinder(CFG['BossRadius'],10.,V(x,12.,2.))
    bore=Part.makeCylinder(d/2,CFG['InsertPocketDepth']+1,V(x,12.,12.-CFG['InsertPocketDepth']))
    entry=Part.makeCone(d/2,d/2+CFG['InsertEntryChamfer'],CFG['InsertEntryChamfer'],V(x,12.,12.-CFG['InsertEntryChamfer']))
    relief=Part.makeCylinder(CFG['BoltReliefDiameter']/2,CFG['BoltReliefDepth']+1,V(x,12.,12.-CFG['BoltReliefDepth']))
    hardware_coupon=hardware_coupon.fuse(post.cut(bore.fuse(entry).fuse(relief)))
seat=Part.makeBox(18.,20.,CFG['LidThickness'],V(58.,2.,2.))
hardware_coupon=hardware_coupon.fuse(seat)
hardware_coupon=hardware_coupon.cut(Part.makeCylinder(CFG['LidScrewDiameter']/2,CFG['LidThickness']+4,V(67.,12.,-1)))
hardware_coupon=hardware_coupon.cut(Part.makeCylinder(CFG['HeadDiameter']/2,CFG['HeadRecessDepth']+1,V(67.,12.,2.+web))).removeSplitter()
report['hardware_fit_coupon']={'bores_left_to_right_mm':[3.7,3.8,3.9],'insert_pocket_depth_mm':CFG['InsertPocketDepth'],'head_recess_diameter_depth_mm':[CFG['HeadDiameter'],CFG['HeadRecessDepth']],'solid':inspect_shape('hardware coupon',hardware_coupon)}
hardware_mesh=MeshPart.meshFromShape(Shape=hardware_coupon,LinearDeflection=.06,AngularDeflection=.12,Relative=False)
assert hardware_mesh.isSolid() and not hardware_mesh.hasNonManifolds() and not hardware_mesh.hasSelfIntersections()
hardware_mesh.write(str(ROOT/'m3-insert-head-fit-coupon.stl'))
hardware_coupon.exportStep(str(ROOT/'m3-insert-head-fit-coupon.step'))

guide_coupon=Part.makeBox(18.,18.,CFG['AdapterThickness'])
one_guide=adapter_guides[0].Shape.copy()
one_guide.translate(V(2.-one_guide.BoundBox.XMin,2.-one_guide.BoundBox.YMin,0))
guide_coupon=guide_coupon.fuse(one_guide).removeSplitter()
report['zip_tie_guide_coupon']=inspect_shape('zip-tie guide coupon',guide_coupon)
guide_mesh=MeshPart.meshFromShape(Shape=guide_coupon,LinearDeflection=.06,AngularDeflection=.12,Relative=False)
assert guide_mesh.isSolid() and not guide_mesh.hasNonManifolds() and not guide_mesh.hasSelfIntersections()
guide_mesh.write(str(ROOT/'zip-tie-guide-test.stl'))
guide_coupon.exportStep(str(ROOT/'zip-tie-guide-test.step'))

Part.makeCompound([base_shape,lid_shape,adapter_shape]).exportStep(str(ROOT/'bed-sensor-enclosure.step'))
adapter_print=adapter_shape.copy();adapter_print.translate(V(0,0,adapter_height))
adapter_print.exportStep(str(ROOT/'bed-frame-zip-tie-mount.step'))
for n,s in [('base',base_shape),('lid',lid_shape),('zip-tie-mount',adapter_shape)]: s.exportBrep(str(ROOT/f'{n}.brep'))
doc.recompute()
doc.saveAs(str(ROOT/'bed-sensor-enclosure.FCStd'))

# Exercise a real fit-critical edit/recompute, then restore the delivered model.
old_vol=base_final.Shape.Volume
spec.set('B'+str(list(CFG).index('ConnectorDiameter')+3),'16.8 mm')
doc.recompute()
assert base_final.Shape.isValid() and base_final.Shape.Volume<old_vol
spec.set('B'+str(list(CFG).index('ConnectorDiameter')+3),str(CFG['ConnectorDiameter'])+' mm')
doc.recompute()
assert abs(base_final.Shape.Volume-old_vol)<1e-4
report['checks']['connector_parameter_recompute']='passed: enlarged to 16.8 mm, then restored'
old_lid_vol=lid_final.Shape.Volume
spec.set('B'+str(list(CFG).index('HeadRecessDepth')+3),'3.4 mm')
doc.recompute()
assert lid_final.Shape.isValid() and lid_final.Shape.Volume<old_lid_vol
spec.set('B'+str(list(CFG).index('HeadRecessDepth')+3),str(CFG['HeadRecessDepth'])+' mm')
doc.recompute()
assert abs(lid_final.Shape.Volume-old_lid_vol)<1e-4
report['checks']['head_recess_parameter_recompute']='passed: deepened to 3.4 mm, then restored'
old_base_vol=base_final.Shape.Volume
spec.set('B'+str(list(CFG).index('InsertBoreDiameter')+3),'3.9 mm')
doc.recompute()
assert base_final.Shape.isValid() and base_final.Shape.Volume<old_base_vol
spec.set('B'+str(list(CFG).index('InsertBoreDiameter')+3),str(CFG['InsertBoreDiameter'])+' mm')
doc.recompute()
assert abs(base_final.Shape.Volume-old_base_vol)<1e-4
report['checks']['insert_bore_parameter_recompute']='passed: enlarged to 3.9 mm, then restored'
old_adapter_vol=adapter_final.Shape.Volume
spec.set('B'+str(list(CFG).index('AdapterSlotWidth')+3),'10.5 mm')
doc.recompute()
assert adapter_final.Shape.isValid() and abs(adapter_final.Shape.Volume-old_adapter_vol)>1e-4
spec.set('B'+str(list(CFG).index('AdapterSlotWidth')+3),str(CFG['AdapterSlotWidth'])+' mm')
doc.recompute()
assert abs(adapter_final.Shape.Volume-old_adapter_vol)<1e-4
report['checks']['adapter_slot_parameter_recompute']='passed: widened to 10.5 mm, then restored'
report['status']='CAD and STL geometry validated; physical part fit pending measurement/coupon'
(ROOT/'validation.json').write_text(json.dumps(report,indent=2)+'\n')

# Compact display meshes, for a preview rendered directly from the CAD model.
render_parts=[]
def display_mesh(name,shape,color,group):
    pts,tris=shape.tessellate(.22)
    render_parts.append({'name':name,'vertices':[[p.x,p.y,p.z] for p in pts],'triangles':tris,'color':color,'group':group})
display_mesh('Base',base_shape,[.17,.30,.39],'base')
display_mesh('Lid',lid_shape,[.17,.30,.39],'lid')
display_mesh('ZipTieAdapter',adapter_shape,[.75,.47,.16],'adapter')
display_mesh('HardwareCoupon',hardware_coupon,[.17,.30,.39],'coupon')
display_mesh('GuideCoupon',guide_coupon,[.75,.47,.16],'guide_coupon')
for o in references.Group:
    display_mesh(o.Label,o.Shape,json.loads(o.DisplayColor),'reference')
(ROOT/'preview_meshes.json').write_text(json.dumps(render_parts,separators=(',',':')))
print(json.dumps({'output_directory':str(ROOT),'model':'bed-sensor-enclosure.FCStd','case_mm':[CFG['OuterWidth'],CFG['OuterDepth'],CFG['BaseHeight']+CFG['LidThickness']],'validation':report['status'],'parts':report['parts'],'mesh_checks':mesh_outputs},indent=2))
