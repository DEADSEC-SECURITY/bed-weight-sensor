# Modular bed-weight sensor

Design files for a five-leg bed sensor: four corner half-bridge load cells, one center half-bridge cell, two HX711 modules, and an ESP32-H2 development board in a printable enclosure. The intended destination is Home Assistant; firmware and integration are not included yet.

**Status: design preview, not a physically validated build.** CAD geometry and schematic checks have passed. Printing, real component fit, load-cell mounting, electrical bring-up, calibration, noise/drift measurements, and Home Assistant integration remain to be tested.

![Actual CAD enclosure preview](images/enclosure-preview.png)

## Downloads

[Download the design-preview release](https://github.com/DEADSEC-SECURITY/bed-weight-sensor/releases/tag/v0.1.0-design-preview)

- [Enclosure R3 ZIP — FreeCAD, STEP, STL, coupons and build notes](https://github.com/DEADSEC-SECURITY/bed-weight-sensor/releases/download/v0.1.0-design-preview/bed-sensor-enclosure-r3.zip)
- [Schematic R1 ZIP — KiCad project, PDF, wiring tables and validation](https://github.com/DEADSEC-SECURITY/bed-weight-sensor/releases/download/v0.1.0-design-preview/bed-sensor-schematic-r1.zip)
- [Three-page wiring schematic PDF](https://github.com/DEADSEC-SECURITY/bed-weight-sensor/releases/download/v0.1.0-design-preview/bed-sensor-wiring.pdf)

The editable sources are also available directly in [enclosure/](enclosure/) and [schematic/](schematic/). CAD uses FreeCAD; schematics were created and checked with KiCad 10.0.8. No PCB or firmware is included.

## How it works

The four corner cells form one full bridge for HX711 #1. The center cell uses a second HX711 with two external equal 1 kΩ, 0.1% low-drift completion resistors. This gives **two measurement groups, not five independent leg weights**. Calibrate each group separately before adding calibrated weights. The corner bridge topology follows the [SparkFun Load Sensor Combinator](https://github.com/sparkfun/Load_Sensor_Combinator).

A five-port GX16-4 panel makes the sensor harness detachable. Every cable uses contact 1 = outer A, 2 = center tap C, 3 = outer B, 4 = shield/drain. Identify wires by resistance and normalize polarity; do not assume colors. Shields terminate at controller low-voltage GND only, with their sensor ends insulated. **Do not connect to outlet protective earth.**

The ESP32-H2 has **no Wi-Fi**. A compatible Thread/Zigbee/BLE firmware and Home Assistant path must be developed and tested. Removing the center sensor can be handled by ignoring that group; removing a corner sensor requires bridge changes.

See the complete [wiring guide](schematic/WIRING_GUIDE.md), [connector table](schematic/connector-wiring.csv), and [extra electrical parts](schematic/extra-parts.csv). Check actual HX711 excitation voltage and USB-C breakout CC terminations before connecting the harness. Disconnect the separate power input before plugging in a programming USB cable.

## Printable enclosure

- Main closed body: 170 × 110 × 43.2 mm.
- Five nominal GX16-4 openings and rear USB-C breakout opening.
- One ESP32-H2-DevKitM-1-style board and two nominal 34 × 21 mm HX711 boards.
- Four M3 × 8 socket cap bolts and four M3 heat-set inserts for the lid; bolt heads are recessed.
- Separate 170 × 110 × 11.2 mm zip-tie mounting frame, attached with four M3 × 16 socket cap bolts and four additional inserts.
- Selected inserts: M3, 6 mm long, 4.2 mm knurl OD. Eight total with the detachable mount.

**Print the connector/USB, insert/head and zip-tie guide coupons first.** Board sizes, connector nuts, USB socket height, printer tolerances and actual hardware still need a physical fit check. The case is not a load-bearing bed foot or a rated structural part. Sensor-foot mechanical supports are not supplied.

Read [BUILD_NOTES.txt](enclosure/BUILD_NOTES.txt) and [MOUNT_ASSEMBLY.txt](enclosure/MOUNT_ASSEMBLY.txt) before printing. The R3 base is required for the detachable mount. Reference board/connector models are not printable components.

![Detachable mounting frame](images/mount-assembly-preview.png)

## Validation

The CAD checks cover valid closed solids, watertight meshes, modeled clearances, fastener engagement and tie-guide passage. The KiCad ERC reports zero violations under its default profile; exported netlist checks cover the chosen GPIO, power, shields and bridge connections. A numerical resistor-network model checks ideal response polarity and corner symmetry. These checks do not prove physical strength, noise performance, drift, accuracy, sensor wire colors or load capacity.

Validation reports and reproducible generators are included with each design. Re-running a generator overwrites generated CAD or schematic files; keep manual edits separately.

## Installation illustration

![AI-generated mounting concept](images/installed-concept.png)

**AI-generated concept illustration on a generic rail. This is not a photo of a real installation.** Use the CAD files for dimensions.

## Cable planning

Measure the actual routed distance along the frame and allow service slack and strain relief. As one planning example, four 3.66 m corner cables plus one 0.91 m center cable total about **15.55 m** before trimming. A 15.24 m (50 ft) spool is slightly short for that exact plan. Cable shielding does not eliminate the need to test long bridge leads for noise and drift.

## Remaining build work

Physical fit and assembly, a suitable load path at each foot, sensor polarity tests, voltage checks, separate group calibration, drift/noise tests, firmware, and Home Assistant integration. Photos and real measurement results can be added after the installation.
