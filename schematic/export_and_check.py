"""Export the current project with real KiCad tools and verify its netlist."""
from pathlib import Path
import subprocess,shutil,sys
ROOT=Path(__file__).resolve().parent
cli=shutil.which('kicad-cli')
if not cli:
    portable=ROOT.parent/'software'/'kicad-cli'
    if portable.exists():cli=str(portable)
if not cli:raise SystemExit('Install KiCad and put kicad-cli on PATH.')
source=ROOT/'bed-weight-sensor.kicad_sch'
(ROOT/'logs').mkdir(exist_ok=True)
commands={
 'erc':['sch','erc',str(source),'--format','json','--output',str(ROOT/'erc.json'),'--exit-code-violations'],
 'pdf':['sch','export','pdf',str(source),'--output',str(ROOT/'bed-sensor-wiring.pdf')],
 'svg':['sch','export','svg',str(source),'--output',str(ROOT/'svg')+'/'],
 'netlist':['sch','export','netlist',str(source),'--format','kicadxml','--output',str(ROOT/'bed-weight-sensor.net.xml')]}
for name,args in commands.items():
    result=subprocess.run([cli]+args,capture_output=True,text=True)
    (ROOT/'logs'/f'{name}.log').write_text(result.stdout+result.stderr)
    if result.returncode:
        print(result.stdout,result.stderr);raise SystemExit(result.returncode)
    print(name+': passed')
subprocess.run([sys.executable,str(ROOT/'validate_design.py')],check=True)
