"""Save native FreeCAD view providers in a separate offscreen CAD process."""
from pathlib import Path
import json
import os
import sys
sys.path.insert(0, '/usr/lib/freecad/lib')
import FreeCAD as App
import FreeCADGui as Gui
Gui.showMainWindow()
root=Path(__file__).resolve().parent
doc=App.openDocument(str(root/'bed-sensor-enclosure.FCStd'))
for obj in doc.Objects:
    if obj.ViewObject:
        obj.ViewObject.Visibility=False
        if 'Shape' in obj.PropertiesList:
            obj.ViewObject.LineColor=(.12,.19,.23)
            obj.ViewObject.ShapeColor=(.42,.50,.54)
            obj.ViewObject.DisplayMode='Flat Lines'
doc.getObject('PrintableParts').ViewObject.Visibility=True
doc.getObject('ReferenceParts').ViewObject.Visibility=True
doc.getObject('Construction').ViewObject.Visibility=False
for obj in doc.getObject('ReferenceParts').Group:
    obj.ViewObject.Visibility=True
    obj.ViewObject.ShapeColor=tuple(json.loads(obj.DisplayColor))
    obj.ViewObject.DisplayMode='Flat Lines'
for name in ('Dimensions','FitNotes'):
    obj=doc.getObject(name)
    if obj.ViewObject:
        obj.ViewObject.Visibility=True
base=doc.getObject('Base'); lid=doc.getObject('Lid')
base.ViewObject.Visibility=True; base.ViewObject.ShapeColor=(.17,.30,.39)
lid.ViewObject.Visibility=False; lid.ViewObject.ShapeColor=(.17,.30,.39)
mount=doc.getObject('ZipTieAdapter')
mount.ViewObject.Visibility=True; mount.ViewObject.ShapeColor=(.75,.47,.16)
doc.recompute()
Gui.activeDocument().activeView().viewAxonometric()
Gui.activeDocument().activeView().fitAll()
doc.save()
assert not base.Shape.isNull() and base.Shape.isValid()
assert not lid.Shape.isNull() and lid.Shape.isValid()
print('Saved native colors, object visibility and isometric view.',flush=True)
# FreeCAD 1.1 / Python 3.14 can crash during the standalone Qt/Python shutdown
# after all writes are complete. This exits ONLY this separate styling process.
os._exit(0)
