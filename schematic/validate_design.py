"""Check KiCad's exported connectivity, and solve the actual bridge networks."""
from pathlib import Path
import json,csv,xml.etree.ElementTree as ET
import numpy as np

ROOT=Path(__file__).resolve().parent
xml=ET.parse(ROOT/'bed-weight-sensor.net.xml').getroot()
erc=json.loads((ROOT/'erc.json').read_text())
violations=[v for s in erc['sheets'] for v in s.get('violations',[])]
assert not violations,violations
nodes={}
members={}
for n in xml.findall('./nets/net'):
    net=n.get('name');members[net]=[]
    for pin in n.findall('node'):
        key=(pin.get('ref'),pin.get('pin'))
        assert key not in nodes,key
        nodes[key]=net;members[net].append(key)
def same(net,*pins):
    for pin in pins:assert nodes[pin]==net,(pin,net,nodes[pin])
same('+5V',('J6','VBUS'),('U1','J1.14'))
same('+3V3',('U1','J1.1'),('U2','VCC'),('U3','VCC'))
same('GND',('J6','GND'),('U1','J1.13'),('U2','GND'),('U3','GND'))
for n in range(1,6):same('GND',(f'J{n}','4'))
same('HX1_DT',('U1','J3.4'),('U2','DT'))
same('HX1_SCK',('U1','J3.5'),('U2','SCK'),('R3','1'))
same('HX2_DT',('U1','J3.7'),('U3','DT'))
same('HX2_SCK',('U1','J3.9'),('U3','SCK'),('R4','1'))
for n in range(1,6):
    for jp,lp in [('1','A'),('2','C'),('3','B')]:
        assert nodes[(f'J{n}',jp)]==nodes[(f'LC{n}',lp)]
# This independent table is the SparkFun Eagle netlist reduced to sensor pins,
# with JP1..4 remapped to J1..4 and its connector pin3=center -> our contact2.
manufacturer_reference={
 'B12':{('J1','3'),('J2','3')},'B13':{('J1','1'),('J3','1')},
 'B24':{('J2','1'),('J4','1')},'B34':{('J3','3'),('J4','3')},
 'HX1_E_MINUS':{('J1','2'),('U2','E-')},'HX1_E_PLUS':{('J4','2'),('U2','E+')},
 'HX1_A_MINUS':{('J2','2'),('U2','A-')},'HX1_A_PLUS':{('J3','2'),('U2','A+')}}
for net,pins in manufacturer_reference.items():same(net,*pins)
same('HX2_E_PLUS',('J5','1'),('R1','1'),('U3','E+'))
same('HX2_E_MINUS',('J5','3'),('R2','2'),('U3','E-'))
same('HX2_A_PLUS',('R1','2'),('R2','1'),('U3','A+'))
same('HX2_A_MINUS',('J5','2'),('U3','A-'))

def solve_bridge(which,changes):
    adc='U2' if which=='corners' else 'U3'
    ids=range(1,5) if which=='corners' else [5]
    edges=[]
    for i in ids:
        ref=f'LC{i}';delta=changes.get(i,0.)
        edges.extend([(nodes[(ref,'A')],nodes[(ref,'C')],1000.+delta),
                      (nodes[(ref,'C')],nodes[(ref,'B')],1000.)])
    if which=='center':
        for ref in ('R1','R2'):edges.append((nodes[(ref,'1')],nodes[(ref,'2')],1000.))
    fixed={nodes[(adc,'E+')]:3.0,nodes[(adc,'E-')]:0.0}
    unknown=sorted({n for a,b,_ in edges for n in (a,b)}-set(fixed))
    mat=np.zeros((len(unknown),len(unknown)));rhs=np.zeros(len(unknown))
    for a,b,resistance in edges:
        for n,other in ((a,b),(b,a)):
            if n in fixed:continue
            j=unknown.index(n);g=1./resistance;mat[j,j]+=g
            if other in fixed:rhs[j]+=g*fixed[other]
            else:mat[j,unknown.index(other)]-=g
    values=dict(fixed);values.update(zip(unknown,np.linalg.solve(mat,rhs)))
    return values[nodes[(adc,'A+')]]-values[nodes[(adc,'A-')]]

base1=solve_bridge('corners',{});base2=solve_bridge('center',{})
assert abs(base1)<1e-12 and abs(base2)<1e-12
responses={f'LC{i}':solve_bridge('corners' if i<5 else 'center',{i:1.}) for i in range(1,6)}
assert all(v>0 for v in responses.values()),responses
assert max(responses[f'LC{i}'] for i in range(1,5))-min(responses[f'LC{i}'] for i in range(1,5))<1e-12
summed=sum(responses[f'LC{i}'] for i in range(1,5))
all_loaded=solve_bridge('corners',{i:1. for i in range(1,5)})
linearity_error=abs(all_loaded-summed)/summed
assert linearity_error<0.001
with (ROOT/'all-net-connections.csv').open('w') as fh:
    w=csv.writer(fh);w.writerow(['Net','Reference','Pin'])
    for net,pins in members.items():
        if net.startswith('unconnected-'):continue
        for ref,pin in pins:w.writerow([net,ref,pin])
result={'kicad_version':erc['kicad_version'],'sheets':len(erc['sheets']),
 'erc_violations':len(violations),'component_count':len(xml.findall('./components/comp')),
 'checks':{'power_rails_and_GPIO_mapping':'passed','all_5_connector_pinouts':'passed',
 'controller_end_shields_on_GND':'passed','corner_topology_matches_SparkFun':'passed',
 'center_completion_resistors':'passed','balanced_unloaded_ideal_bridges':'passed',
 'positive_response_for_each_of_5_sensors':'passed','equal_corner_sensitivity':'passed'},
 'ideal_bridge_test':{'excitation_v':3.0,'nominal_arm_ohms':1000.,'active_arm_change_ohms':1.,
 'differential_response_v':responses,'corner_small_signal_superposition_relative_error':linearity_error,
 'interpretation':'Connectivity / polarity model only; not measured sensor calibration or an accuracy claim.'},
 'physical_checks_pending':['Identify sensor center tap and normalize A/B using center test port.',
 'Confirm actual devkit header labels and HX711 terminal labels.',
 'Verify HX711 E+ to E- excitation is within chip range at 3.3V module power.',
 'Verify USB-C breakout sink CC resistors or use a proper 5V USB-A-to-C supply.',
 'Calibrate the two bridge groups separately.']}
(ROOT/'validation.json').write_text(json.dumps(result,indent=2)+'\n')
print(json.dumps(result,indent=2))
