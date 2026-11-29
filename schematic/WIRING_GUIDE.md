# Bed sensor wiring — revision 1

Open `bed-weight-sensor.kicad_pro` in KiCad 10. The project contains three
editable schematic sheets and a local symbol library. The PDF contains the
same three sheets. This design connects existing boards and a cable harness;
it contains no PCB layout. Symbols use the board's printed terminal names,
not the HX711 IC's package pin numbers.

## How the five cells are read

- J1–J4 are the four corners. Their three-wire cells form one full bridge
  feeding U2, the first HX711's channel A at gain 128. All four corner cells
  must be connected and have the same load-response polarity.
- J5 is the center leg. R1 and R2 complete its bridge for U3, the second
  HX711's channel A at gain 128. Use two equal 1 kΩ, 0.1% low-drift resistors;
  a matched pair or matched dual network is preferable. They are external
  parts in the box, not assumed to be present on the HX711 module.
- The result is a corner-group measurement plus a center measurement. It
  does not provide five individual leg readings. Calibrate the two bridge
  groups separately, then add their calibrated forces/weights. Their raw
  readings have different sensitivities and must not simply be added.
- If a new bed has no center leg, leave J5 unplugged and disable/ignore U3
  in firmware. Removing one of the four corner cells requires a bridge
  redesign or a suitable dummy/completion circuit, not just a code change.

## Controller and module connections

| From | To |
| --- | --- |
| USB-C breakout VBUS / V+ | ESP32-H2 devkit **5V**, J1 header contact 14 |
| USB-C breakout GND / V- | Common low-voltage GND |
| ESP32-H2 devkit GND, J1 contact 13 | Common GND |
| ESP32-H2 devkit 3V3, J1 contact 1 | **Both HX711 VCC pins** |
| Both HX711 GND pins | Common GND |
| HX711 #1 DT / DOUT | GPIO10, ESP J3 contact 4 |
| HX711 #1 SCK / CLK | GPIO11, ESP J3 contact 5 |
| HX711 #2 DT / DOUT | GPIO12, ESP J3 contact 7 |
| HX711 #2 SCK / CLK | GPIO22, ESP J3 contact 9 |

Keep the devkit's factory power-measurement jumper installed. These header
references follow Espressif's ESP32-H2-DevKitM-1 documentation and match the
supplied board style; confirm the silk-screen GPIO labels on the actual board.
Avoid GPIO8/9/25 boot straps, GPIO13/14 crystal pins, and GPIO26/27 USB pins.
The chosen GPIO10/11/12/22 do not use those functions.

This wiring powers both single-VCC HX711 modules from **3.3 V**, so their
digital outputs are compatible with the ESP32-H2. Do not substitute 5 V
module power in this diagram. With no cells connected, measure each module's
E+ relative to E-: the HX711 analog supply/bridge excitation must be in its
2.6–5.5 V specified range, and will normally be below the 3.3 V input on these
generic regulator-equipped boards. Check the actual boards before attaching
the sensor harness. A board that cannot meet this needs a revised power design.

Install C2 (100 nF) close to U2 VCC/GND and C3 (100 nF) close to U3 VCC/GND.
C1 (10 µF) is on the 3.3 V bus. Use suitable voltage ratings (at least 6.3 V)
and observe polarity if C1 is polarized. The devkit and HX711 boards retain
their existing onboard components. R3 and R4 are 10 kΩ clock pull-downs.
Keep the short digital wiring inside the enclosure away from bridge inputs.
Use the modules' default 10 samples/s setting for initial bring-up.

## USB-C power and programming

Use a normal regulated 5 V USB supply with no high-voltage trigger board.
J6 is power only; its D+ and D- pads remain unconnected. Its socket and CC
termination are internal to the purchased breakout and are not duplicated
as loose parts in this schematic. USB-C-to-C operation requires separate
5.1 kΩ pull-downs from CC1 to GND and CC2 to GND on that breakout. The seller's
dimensional listing did not establish their presence: inspect/measure the
board, or initially use a proper USB-A-to-C cable and 5 V USB-A supply.
If the board lacks the necessary CC terminations, fit them at accessible CC
pads or use a breakout that includes them. Do not add a second set if present.

Espressif specifies mutually exclusive power-input options. Disconnect J6's
external USB power before connecting a PC to either onboard devkit USB port.
During programming the PC powers the devkit and its 3.3 V peripheral supply.
No power-source ORing or automatic switching circuit is included here.

## The GX16-4 cable pinout

Use the connector's stamped contact numbers. The solder-side and mating-side
views are mirrored; this is an electrical pin assignment, not a hole-position
drawing. Make all five cable assemblies use this same functional pinout:

| Contact | Sensor-end function |
| --- | --- |
| 1 | Outer wire A |
| 2 | Center-tap wire C |
| 3 | Outer wire B |
| 4 | Cable shield/drain, connected at the controller end only |

**Do not assign these functions by wire color.** With the cell unplugged and
power off, measure all three wire-pair resistances. The pair with the largest
resistance is the two outer wires; the remaining wire is C. C-to-each-outer
will be approximately half the total resistance for a healthy equal-arm cell.
Mark C and temporarily choose A/B for the other two wires.

Use center port J5 to test each cell, one at a time, before final assembly:

1. Connect the two precision completion resistors and HX711 #2 as drawn.
2. Power off, plug the test cell into J5, then power on and wait for a stable
   HX711 channel-A reading. Record the unloaded raw reading.
3. Apply a known small force in the cell's intended mounting direction.
   The raw A+ minus A- reading should increase. If it decreases, power off
   and exchange **only cable contacts 1 and 3** for that cell. Do not move C.
4. Mark the completed cable and repeat for all five cells. Keep the sensor's
   intended mechanical mounting orientation consistent during this test.
5. Power off before moving the tested cells to their assigned ports.

This normalizes sensor polarity without pretending the kit's wire colors
are standardized. Numerical model tests assume this polarity normalization;
they do not identify the real wires or calibrate the physical sensors.

## Connections inside the box

| Internal junction / HX711 terminal | Connector contacts |
| --- | --- |
| B12 | Join J1.3 and J2.3 |
| B13 | Join J1.1 and J3.1 |
| B24 | Join J2.1 and J4.1 |
| B34 | Join J3.3 and J4.3 |
| U2 E- | J1.2 |
| U2 A- | J2.2 |
| U2 A+ | J3.2 |
| U2 E+ | J4.2 |
| U3 E+ | J5.1 and R1.1 |
| U3 E- | J5.3 and R2.2 |
| U3 A- | J5.2 |
| U3 A+ | Junction of R1.2 and R2.1 |

The four corner **center taps** are used as the bridge's four terminals.
Do not assume all cable contact 1s go to E+ or all contact 3s go to E-.
That would be a different circuit. The B12/B13/B24/B34 joins can be made on
insulated terminal strips or a small piece of perfboard. No new manufactured
PCB is required. Keep the junctions mechanically secure and insulated.

Unused HX711 B+ and B- terminals remain unconnected. Both converters are used
on channel A; this avoids switching to their lower-gain B channels.

## Shield and ground

Bring all five cable shields/drains through contact 4 to one common GND
junction at the controller electronics. Connect the USB ground, ESP ground,
and both HX711 grounds to that low-voltage ground. Insulate each drain at the
sensor foot so it cannot touch the load-cell body or bed frame. The sensor
legs do not receive a separate ground wire in place of A/B/C.

**Do not connect this project to an outlet's protective-earth contact.**
The GX16 metal shell is not assumed to be electrically bonded to contact 4;
check continuity if you deliberately terminate the cable shield to a shell.

## Validation and remaining checks

KiCad's native electrical-rule checker reports zero violations. The exported
native netlist is checked for power rails, GPIO mapping, all five connector
assignments, shield grounding, and the four-cell topology. A resistor-network
solver checks that loading any cell produces a positive response with the
defined A/B convention, and that all four corners have equal ideal sensitivity.
The result does not establish actual wire colors, noise, temperature drift,
load ratings, physical sensor mounting, or calibrated weight accuracy.

Before soldering, confirm actual terminal labels, sensor resistance/polarity,
module supply voltages and USB-C CC terminations. Calibrate the two bridge
groups separately with known forces; account for any mechanical bypass of
the sensors. Firmware, Thread/Zigbee transport, and Home Assistant integration
are outside this schematic task. ESP32-H2 has no Wi-Fi.

To regenerate from the source, run `python build_schematic.py`, then
`python export_and_check.py`. The numerical check requires NumPy. Hand edits
to the schematic are preserved unless you explicitly rerun the generator.

## Primary references

- [Espressif DevKitM-1 headers and power options](https://docs.espressif.com/projects/esp-dev-kits/en/latest/esp32h2/esp32-h2-devkitm-1/user_guide.html)
- [HX711 manufacturer datasheet](https://cdn.sparkfun.com/datasheets/Sensors/ForceFlex/hx711_english.pdf)
- [SparkFun Load Sensor Combinator source](https://github.com/sparkfun/Load_Sensor_Combinator/blob/master/Hardware/SparkFun%20Load%20Sensor%20Combinator.sch)
- [SparkFun sensor wiring and controller-end shield guidance](https://github.com/sparkfun/Load_Sensor_Combinator)
- [TI USB Type-C sink termination guidance](https://www.ti.com/lit/ds/symlink/tps25858-q1.pdf)
- [Purchased USB-C breakout](https://www.amazon.com/dp/B0CB395L99)

