"""Generate a self-contained, editable three-sheet KiCad module wiring design.

This is a harness/module schematic, not a PCB layout. All module symbols are
embedded; their pin numbers refer to printed module labels or devkit headers.
"""
from pathlib import Path
import csv
import json
import uuid

ROOT=Path(__file__).resolve().parent
PROJECT='bed-weight-sensor'
NS=uuid.UUID('746dc8a2-c54a-49f1-b969-e9a994a97be1')
def uid(s): return str(uuid.uuid5(NS,s))
def q(s): return json.dumps(str(s),ensure_ascii=False)
def f(n): return f'{n:.4f}'.rstrip('0').rstrip('.') or '0'
def effect(size=1.27,justify='',hide=False):
    return f'(effects (font (size {f(size)} {f(size)}))'+(f' (justify {justify})' if justify else '')+(' (hide yes)' if hide else '')+')'
def prop(name,value,x,y,size=1.27,hide=False,justify=''):
    return f'(property {q(name)} {q(value)} (at {f(x)} {f(y)} 0) {effect(size,justify,hide=hide)})'
def line(points,width=.254):
    return '(polyline (pts '+' '.join(f'(xy {f(x)} {f(y)})' for x,y in points)+f') (stroke (width {f(width)}) (type default)) (fill (type none)))'
def rect(x1,y1,x2,y2):
    return f'(rectangle (start {f(x1)} {f(y1)}) (end {f(x2)} {f(y2)}) (stroke (width 0.254) (type default)) (fill (type background)))'

SYMS={}
def module(name,reference,pins,w,h):
    # pin entries: number, name, electrical type, local x, local y, angle
    graphics=[rect(-w/2,h/2,w/2,-h/2)]
    make_symbol(name,reference,pins,graphics,h/2+4)
def make_symbol(name,reference,pins,graphics,ref_y):
    symbols=[f'(symbol {q("BedSensor:"+name)} (pin_names (offset 0.762)) (exclude_from_sim no) (in_bom yes) (on_board no)',
             prop('Reference',reference,0,ref_y),prop('Value',name,0,ref_y-2.54),
             f'(symbol {q(name+"_0_1")} '+''.join(graphics)+')',f'(symbol {q(name+"_1_1")}']
    for number,label,typ,x,y,angle in pins:
        symbols.append(f'(pin {typ} line (at {f(x)} {f(y)} {angle}) (length 5.08) (name {q(label)} {effect(1.016)}) (number {q(number)} {effect(1.016)}))')
    symbols.extend([')',')'])
    SYMS[name]={'text':'\n'.join(symbols),'pins':pins,'ref_y':ref_y}

module('ESP32_H2_DevKitM_1','U',[
 ('J1.14','5V [J1.14]','power_in',-35.56,22.86,0),
 ('J1.13','GND [J1.13]','power_in',-35.56,12.7,0),
 ('J1.1','3V3 [J1.1]','power_out',35.56,22.86,180),
 ('J3.4','GPIO10 [J3.4]','input',35.56,7.62,180),
 ('J3.5','GPIO11 [J3.5]','output',35.56,-2.54,180),
 ('J3.7','GPIO12 [J3.7]','input',35.56,-12.7,180),
 ('J3.9','GPIO22 [J3.9]','output',35.56,-22.86,180)],60.96,55.88)
module('HX711_MODULE','U',[
 ('VCC','VCC','power_in',-35.56,17.78,0),('GND','GND','power_in',-35.56,7.62,0),
 ('DT','DT / DOUT','output',-35.56,-2.54,0),('SCK','SCK / CLK','input',-35.56,-12.7,0),
 ('E+','E+','power_out',35.56,22.86,180),('E-','E-','passive',35.56,12.7,180),
 ('A+','A+','input',35.56,2.54,180),('A-','A-','input',35.56,-7.62,180),
 ('B+','B+ unused','input',35.56,-17.78,180),('B-','B- unused','input',35.56,-27.94,180)],60.96,66.04)
module('USB_C_POWER_BREAKOUT','J',[
 ('VBUS','VBUS / V+','power_out',25.4,12.7,180),('GND','GND / V-','power_out',25.4,2.54,180),
 ('D+','D+ unused','passive',25.4,-7.62,180),('D-','D- unused','passive',25.4,-17.78,180)],40.64,45.72)
module('GX16_4','J',[
 ('1','1 OUTER_A','passive',15.24,7.62,180),('2','2 CENTER','passive',15.24,2.54,180),
 ('3','3 OUTER_B','passive',15.24,-2.54,180),('4','4 SHIELD','passive',15.24,-7.62,180)],20.32,20.32)
make_symbol('HALF_BRIDGE_CELL','LC',[
 ('A','OUTER_A','passive',-17.78,7.62,0),('B','OUTER_B','passive',-17.78,-7.62,0),
 ('C','CENTER','passive',17.78,0,180)],
 [line([(-12.7,7.62),(0,7.62),(0,6.35)]),rect(-1.27,6.35,1.27,2.54),
  line([(0,2.54),(0,-2.54)]),rect(-1.27,-2.54,1.27,-6.35),
  line([(0,-6.35),(0,-7.62),(-12.7,-7.62)]),line([(0,0),(12.7,0)]),
  '(circle (center 0 0) (radius 0.508) (stroke (width 0) (type default)) (fill (type outline)))'],14)
make_symbol('R','R', [('1','~','passive',0,8.89,270),('2','~','passive',0,-8.89,90)],
 [rect(-1.27,3.81,1.27,-3.81)],6.35)
make_symbol('C','C',[('1','~','passive',0,7.62,270),('2','~','passive',0,-7.62,90)],
 [line([(0,2.54),(0,.762)]),line([(-2.54,.762),(2.54,.762)]),
  line([(-2.54,-.762),(2.54,-.762)]),line([(0,-.762),(0,-2.54)])],6.35)

ROOT_ID=uid('root')
SHEETS={'root':(ROOT_ID,'1','System power and module wiring'),
        'corners':(uid('corners-root'),'2','Four corner load cells / series bridge'),
        'center':(uid('center-root'),'3','Optional center cell / bridge completion')}
SHEET_IDS={'corners':uid('corners-sheet'),'center':uid('center-sheet')}

class Sheet:
    def __init__(self,key):
        self.key=key;self.items=[];self.used=set();self.i=0;self.components={}
    def ident(self,what):
        self.i+=1;return uid(f'{self.key}-{what}-{self.i}')
    def text(self,s,x,y,size=1.27):
        self.items.append(f'(text {q(s)} (at {f(x)} {f(y)} 0) {effect(size,"left top")} (uuid {q(self.ident("text"))}))')
    def wire(self,a,b):
        assert a!=b
        self.items.append(f'(wire (pts (xy {f(a[0])} {f(a[1])}) (xy {f(b[0])} {f(b[1])})) (stroke (width 0) (type default)) (uuid {q(self.ident("wire"))}))')
    def label(self,net,x,y,angle=0):
        self.items.append(f'(global_label {q(net)} (shape bidirectional) (at {f(x)} {f(y)} {angle}) {effect(1.27,"left" if angle==0 else "right")} (uuid {q(self.ident("label"))}))')
    def nc(self,p):
        self.items.append(f'(no_connect (at {f(p[0])} {f(p[1])}) (uuid {q(self.ident("nc"))}))')
    def junction(self,p):
        self.items.append(f'(junction (at {f(p[0])} {f(p[1])}) (diameter 0) (color 0 0 0 0) (uuid {q(self.ident("junction"))}))')
    def comp(self,name,ref,value,x,y):
        self.used.add(name);sym=SYMS[name];instid=self.ident(ref)
        top=sym['ref_y']
        # Tall modules keep reference/value outside the top edge.
        attrs=[prop('Reference',ref,x,y-top),prop('Value',value,x,y-top+2.54)]
        if name in ('R','C'):
            attrs=[prop('Reference',ref,x+5.08,y-2.54,justify='left'),prop('Value',value,x+5.08,y+1.27,justify='left')]
        attrs+= [prop('Footprint','',x,y,hide=True),prop('Datasheet','',x,y,hide=True)]
        path='/'+ROOT_ID+('/'+SHEET_IDS[self.key] if self.key!='root' else '')
        pins=' '.join(f'(pin {q(p[0])} (uuid {q(self.ident("pin"))}))' for p in sym['pins'])
        self.items.append(f'(symbol (lib_id {q("BedSensor:"+name)}) (at {f(x)} {f(y)} 0) (unit 1) (exclude_from_sim no) (in_bom yes) (on_board no) (dnp no) (uuid {q(instid)}) '+''.join(attrs)+pins+f'(instances (project {q(PROJECT)} (path {q(path)} (reference {q(ref)}) (unit 1)))))')
        points={p[0]:(round(x+p[3],4),round(y-p[4],4)) for p in sym['pins']}
        self.components[ref]={'symbol':name,'value':value,'pins':points}
        return points
    def netpin(self,points,pin,net,side='right',length=7.62):
        p=points[pin];dx=-length if side=='left' else length
        end=(round(p[0]+dx,4),p[1]);self.wire(p,end);self.label(net,*end,180 if side=='left' else 0)
    def save(self,filename):
        shid,page,title=SHEETS[self.key]
        text=['(kicad_sch (version 20250114) (generator "eeschema") (generator_version "10.0")',
              f'(uuid {q(shid)}) (paper "A3")',
              f'(title_block (title {q(title)}) (date "2026-11-29") (rev "1.0") (company "Bed weight sensor / module wiring") (comment 1 "No PCB. Verify actual module labels and sensor wire functions before soldering."))',
              '(lib_symbols '+''.join(SYMS[n]['text'] for n in sorted(self.used))+')']
        text+=self.items
        if self.key=='root': text.append('(sheet_instances (path "/" (page "1")))')
        text.append('(embedded_fonts no))')
        (ROOT/filename).write_text('\n'.join(text)+'\n')

s=Sheet('root')
s.text('BED WEIGHT SENSOR — MODULE WIRING',15,15,2.54)
s.text('5 three-wire load cells / 2 HX711 modules / ESP32-H2 DevKitM-1 / USB-C 5 V power',15,22,1.524)
usb=s.comp('USB_C_POWER_BREAKOUT','J6','Cermant USB-C power breakout',48.26,68.58)
s.netpin(usb,'VBUS','+5V');s.netpin(usb,'GND','GND')
s.nc(usb['D+']);s.nc(usb['D-'])
s.text('Power only. Do not connect data pads.\nVerify breakout CC1 and CC2 each have 5.1k to GND\nfor USB-C-to-C power. Do not duplicate existing resistors.',15,100,1.27)
esp=s.comp('ESP32_H2_DevKitM_1','U1','ESP32-H2 DevKitM-1 (existing board)',78.74,165.1)
for pin,net,side in [('J1.14','+5V','left'),('J1.13','GND','left'),('J1.1','+3V3','right'),
 ('J3.4','HX1_DT','right'),('J3.5','HX1_SCK','right'),('J3.7','HX2_DT','right'),('J3.9','HX2_SCK','right')]:s.netpin(esp,pin,net,side)
s.text('Header references follow Espressif DevKitM-1 drawings.\nAll other devkit pins stay unconnected in this design.\nH2 uses Thread/Zigbee/BLE; it has no Wi-Fi.',16,205,1.27)
for ref,name,cy,num in [('U2','HX711 #1 — FOUR CORNERS',71.12,1),('U3','HX711 #2 — CENTER',167.64,2)]:
    p=s.comp('HX711_MODULE',ref,name,261.62,cy)
    for pin,net in [('VCC','+3V3'),('GND','GND'),('DT',f'HX{num}_DT'),('SCK',f'HX{num}_SCK')]:s.netpin(p,pin,net,'left')
    for pin,net in [('E+',f'HX{num}_E_PLUS'),('E-',f'HX{num}_E_MINUS'),('A+',f'HX{num}_A_PLUS'),('A-',f'HX{num}_A_MINUS')]:s.netpin(p,pin,net)
    s.nc(p['B+']);s.nc(p['B-'])
for ref,cx,net in [('R3',182.88,'HX1_SCK'),('R4',248.92,'HX2_SCK')]:
    p=s.comp('R',ref,'10k',cx,228.6)
    s.netpin(p,'1',net,'left',5.08);s.netpin(p,'2','GND','left',5.08)
for ref,value,cx in [('C1','10uF',30.48),('C2','100nF',76.2),('C3','100nF',121.92)]:
    p=s.comp('C',ref,value,cx,243.84)
    s.netpin(p,'1','+3V3','left',5.08);s.netpin(p,'2','GND','left',5.08)
s.text('C2 at U2 VCC/GND. C3 at U3 VCC/GND. C1 on 3V3 bus.\nR3/R4 hold HX711 clocks low while the ESP resets.\nBoth HX711 boards use 3.3 V power and 3.3 V logic.',180,257,1.27)
s.text('PROGRAMMING: disconnect external USB-C power before plugging either devkit USB port.\nNormal operation uses J6 only. Never feed 5 V into HX711 VCC or ESP 3V3 in this wiring.',15,272,1.27)
for key,x,y in [('corners',320,205),('center',320,222)]:
    name='Corner load-cell bridge' if key=='corners' else 'Center load-cell bridge'
    sheetfile='corner-bridge.kicad_sch' if key=='corners' else 'center-bridge.kicad_sch'
    sid=SHEET_IDS[key]
    s.items.append(f'(sheet (at {x} {y}) (size 78 12) (stroke (width 0) (type default)) (fill (color 0 0 0 0)) (uuid {q(sid)}) '+prop('Sheetname',name,x+39,y-1.27)+prop('Sheetfile',sheetfile,x+39,y+13.27)+f'(instances (project {q(PROJECT)} (path {q("/"+ROOT_ID)} (page {q(SHEETS[key][1])})))))')
s.save(PROJECT+'.kicad_sch')

PORTS={
 'J1':('FRONT LEFT',['B13','HX1_E_MINUS','B12','GND']),
 'J2':('FRONT RIGHT',['B24','HX1_A_MINUS','B12','GND']),
 'J3':('REAR LEFT',['B13','HX1_A_PLUS','B34','GND']),
 'J4':('REAR RIGHT',['B24','HX1_E_PLUS','B34','GND']),
 'J5':('CENTER',['HX2_E_PLUS','HX2_A_MINUS','HX2_E_MINUS','GND'])}
s=Sheet('corners')
s.text('FOUR CORNERS / ONE FULL BRIDGE',15,15,2.54)
s.text('Wire all four corner cells. This is a series bridge, not four parallel sensor outputs.',15,23,1.524)
for i,y in enumerate([66.04,116.84,167.64,218.44],1):
    ref=f'J{i}';where,nets=PORTS[ref]
    j=s.comp('GX16_4',ref,f'GX16-4 / {where}',40.64,y)
    cell=s.comp('HALF_BRIDGE_CELL',f'LC{i}',f'50 kg half bridge / {where}',167.64,y)
    for pin,net in zip(['1','2','3','4'],nets):s.netpin(j,pin,net,'right',7.62)
    for pin,net,side in [('A',nets[0],'left'),('B',nets[2],'left'),('C',nets[1],'right')]:s.netpin(cell,pin,net,side)
s.text('GX16 PIN ASSIGNMENT — SAME CABLE PINOUT ON EVERY LEG',235,42,1.524)
s.text('1 = outer wire A\n2 = center-tap wire C\n3 = outer wire B\n4 = shield / drain at controller end only',235,51,1.524)
s.text('BRIDGE JOIN POINTS INSIDE THE BOX',235,85,1.524)
s.text('B12: join J1.3 to J2.3\nB13: join J1.1 to J3.1\nB24: join J2.1 to J4.1\nB34: join J3.3 to J4.3\n\nJ1.2 -> U2 E-\nJ2.2 -> U2 A-\nJ3.2 -> U2 A+\nJ4.2 -> U2 E+',235,95,1.524)
s.text('A / B / C are FUNCTIONS, not wire colors.\nFind C with a meter: it has about half the\nouter-to-outer resistance to either outer wire.\nUse J5 as a test port to normalize A/B polarity\nbefore plugging cells into the corner ports.\nSee WIRING_GUIDE.md for the exact procedure.',235,180,1.27)
s.text('All five cable shields connect to low-voltage GND\nat the controller end. Insulate the shield at each foot.\nNO outlet protective-earth connection.',235,226,1.524)
s.text('Corner bridge topology verified against SparkFun Load Sensor Combinator (BOB-13281).\nAll four corner cells are required. Removing the center cell does not break this bridge.',15,263,1.27)
s.save('corner-bridge.kicad_sch')

s=Sheet('center')
s.text('OPTIONAL CENTER LEG / COMPLETED HALF BRIDGE',15,15,2.54)
s.text('One three-wire cell + two equal precision resistors. Uses the second HX711 channel A.',15,23,1.524)
j=s.comp('GX16_4','J5','GX16-4 / CENTER',40.64,99.06)
cell=s.comp('HALF_BRIDGE_CELL','LC5','50 kg half bridge / CENTER',167.64,99.06)
nets=PORTS['J5'][1]
for pin,net in zip(['1','2','3','4'],nets):s.netpin(j,pin,net)
for pin,net,side in [('A',nets[0],'left'),('B',nets[2],'left'),('C',nets[1],'right')]:s.netpin(cell,pin,net,side)
r1=s.comp('R','R1','1k 0.1% matched',299.72,76.2)
r2=s.comp('R','R2','1k 0.1% matched',299.72,121.92)
s.netpin(r1,'1','HX2_E_PLUS','left')
s.netpin(r2,'2','HX2_E_MINUS','left')
mid=(299.72,99.06)
s.wire(r1['2'],mid);s.wire(mid,r2['1']);s.wire(mid,(317.5,99.06));s.junction(mid)
s.label('HX2_A_PLUS',317.5,99.06)
s.text('R1 and R2 complete the other half of the bridge.\nUse equal-value, low-drift precision parts; a matched\ndual resistor network is preferable. 1k each is nominal.\nThe divider ratio matters; actual sensor resistance\nand no-load offset must still be checked.',245,157,1.27)
s.text('SENSOR IDENTIFICATION / POLARITY',15,155,1.524)
s.text('With power OFF, measure resistance of all three wire pairs.\nThe largest pair is A-to-B. The remaining wire is the center C.\n\nOn this port, correct A/B orientation makes (A+ minus A-) rise\nwhen the sensor is loaded in its intended mounting direction.\nIf it falls, swap ONLY cable pins 1 and 3 for that sensor.\nPerform this test for all five cells before final assembly.',15,166,1.524)
s.text('CENTER LEG REMOVED?\nLeave J5 unplugged and disable/ignore HX711 #2 in firmware.\nDo not include its floating reading in the total.\n\nTOTAL = calibrated CORNERS + calibrated CENTER.\nCalibrate the two bridge groups separately with known forces.\nThese two boards do not provide five independent leg readings.',245,205,1.27)
s.text('No load-cell wire-color assumption is made. Verify connector stamped pin numbers; solder-side and mating-side views are mirrored.',15,263,1.27)
s.save('center-bridge.kicad_sch')

# Project and local library make editing independent of global library setup.
(ROOT/(PROJECT+'.kicad_pro')).write_text(json.dumps({'meta':{'filename':PROJECT+'.kicad_pro','version':1},'text_variables':{}},indent=2)+'\n')
libtexts=[]
for name,sym in SYMS.items():libtexts.append(sym['text'].replace(q('BedSensor:'+name),q(name),1))
(ROOT/'BedSensor.kicad_sym').write_text('(kicad_symbol_lib (version 20231120) (generator "kicad_symbol_editor")\n'+''.join(libtexts)+')\n')
(ROOT/'sym-lib-table').write_text('(sym_lib_table (version 7) (lib (name "BedSensor") (type "KiCad") (uri "${KIPRJMOD}/BedSensor.kicad_sym") (options "") (descr "Existing modules and three-wire sensor harness")))\n')
with (ROOT/'connector-wiring.csv').open('w') as fh:
    writer=csv.writer(fh);writer.writerow(['Port','Leg','Contact','Cable function','Controller net'])
    for ref,(where,nets) in PORTS.items():
        for pin,function,net in zip(range(1,5),['OUTER_A','CENTER_C','OUTER_B','SHIELD'],nets):writer.writerow([ref,where,pin,function,net])
with (ROOT/'extra-parts.csv').open('w') as fh:
    writer=csv.writer(fh);writer.writerow(['References','Quantity','Value / description','Purpose'])
    writer.writerows([['R1 R2',2,'1k, 0.1%, low drift; matched pair preferred','Center bridge completion'],['R3 R4',2,'10k resistor','HX711 clock pulldowns'],['C1',1,'10uF, >=6.3V, observe polarity if polarized','3.3V bulk bypass'],['C2 C3',2,'100nF ceramic, >=6.3V','Bypass at each HX711 supply']])
(ROOT/'pin-map.json').write_text(json.dumps({'controller':'ESP32-H2 DevKitM-1','hx711_corners':{'dout_gpio':10,'clock_gpio':11,'channel':'A','gain':128,'supply_v':3.3},'hx711_center':{'dout_gpio':12,'clock_gpio':22,'channel':'A','gain':128,'supply_v':3.3,'optional':True},'radio_note':'H2 has no Wi-Fi; Home Assistant transport/firmware is a separate task.'},indent=2)+'\n')
print('Created three-sheet KiCad project:',ROOT/(PROJECT+'.kicad_pro'))
