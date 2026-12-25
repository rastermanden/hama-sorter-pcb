# Hama bead colour sorter – pre-order checks (report only, no layout changes)

Boards: `main-controller/hama_main_controller.kicad_pcb` (Main Controller v2, 108.1 × 70.1 mm, 2 layers) and `sensor-board/hama_sensor_board.kicad_pcb` (sensor board v1, 36.1 × 26.1 mm, 2 layers). Checked on `main` at b2e87e4 (23 Dec 2026, 12:08 CET).
Inspired by Michael W., "14 things to ask your AI agent before you order the PCB": https://x.com/Michaelskywal/status/2136121216729510228
Run: `python3 scripts/preorder_checks.py <board.kicad_pcb> --bom <fab/bom.csv>`. Design-rule log: docs/design-rules-log.md (both boards).
No ordered snapshot exists for either board (no tags, releases, `orders/` or `docs/orders/`). Nothing on either board, in the fab files or in the design rules was changed.

## KiCad ERC / DRC (kicad-cli 9.0.2, all severities)

| Board | ERC | DRC errors | DRC warnings | Unconnected | Schematic parity |
|---|---|---|---|---|---|
| Main controller v2 | 0 | 0 | 2 (silk_over_copper: L2 reference; silk_overlap: L2 reference / C8 silk) | 0 | 0 |
| Sensor board v1 | 0 | 0 | 0 | 0 | 0 |

BOM ↔ CPL: main controller 69 = 69, sensor board 15 = 15, all on top.

## Main controller v2

| # | Check | Result |
|---|---|---|
| 1 | Same-net copper gap < 0.09 mm | **PASS**: 0 gaps; smallest 0.223 mm (FEED_DIR, F.Cu) |
| 2 | Body < 2.5 mm from Edge.Cuts | **WARN**: 4 component bodies: U1 ESP32-S3-WROOM-1 0.70 mm (antenna end toward the top edge, keepout reaches the edge), J10 FEED_SENS 0.95, J9 SENSOR_BUS 2.05, J2 COIL_OUT 2.15. J_USB 0.40 excluded as edge connector; H1–H4 excluded. No ceramic capacitor < 2.5 mm |
| 3 | Mounting hardware keepout | **WARN**: H1–H4 NPTH 3.2 mm (M3). H1: the F.Cu V24_RAW pour lies under the M3 washer (OD 7.6) and hex standoff area; solder mask is not insulation, so use a plastic/insulating washer or keep the pour out. H2–H4: only GND (B.Cu) under the hardware. Enclosure bosses not modelled |
| 4 | Leftover copper | **WARN**: 0 dangling ends; 78 duplicate segments in 65 groups (+3V3 21, +24V 11, +5V 4, …); 72 overlapping segments (longest COIL_IN2 F.Cu 2.8 mm at 152.0, 149.2); 4 GND vias connected on only one layer at (108.4, 130.0), (108.4, 138.0), (108.0, 129.2), (108.0, 138.8), near the USB-C end |
| 5 | Design-rule change log | **WARN**: Default net class clearance 0.15 / track 0.18 mm; min clearance 0.15, min track 0.125; 744 tracks narrower than 0.20 mm (0.13 × 58, 0.15 × 3, 0.16 × 133, 0.18 × 550). Below the 0.20 mm baseline, no approval recorded |
| 6 | Thermal / tombstone | **WARN**: 42 of 60 zone-connected pads are solid, mostly +24V/power pads on F.Cu pours (electrolytics C1, C12, C15, C18, C25, buck parts L1/L2, USB VBUS pads); 32 of 37 0402/0603 passives flagged for tombstone risk, 23 of them with a via-in-pad on one pad only |
| 7 | Polarity / orientation | **WARN**: script lists 18 parts without a silk polarity mark. Manual look: the six electrolytics C1, C5, C12, C15, C18, C25 have a "+" drawn in footprint silk (false positives), and J1 24 V terminal has a pin-1 marker. Real gaps: J3–J8 (2.54 mm pin headers for motors/endstops), J9 and J10 (JST-XH) have no pin-1 mark; U4–U6 TMC2209 StepStick sockets have no pin-1 mark. J_USB is not polarized in a damaging way. Diodes, LEDs, Q1 and ICs have marks. CPL rotation/position matches all placed parts |

## Sensor board v1

| # | Check | Result |
|---|---|---|
| 1 | Same-net copper gap < 0.09 mm | **PASS**: 0 gaps |
| 2 | Body < 2.5 mm from Edge.Cuts | **WARN**: J1 JST-XH 7P 1.35 mm, U3 ITR8307 1.90 mm. H1–H4 excluded. No ceramic capacitor < 2.5 mm |
| 3 | Mounting hardware keepout | **WARN**: H1–H4 NPTH 2.7 mm (M2.5). A +5V F.Cu track runs under the hardware: H2 under the pan head (nearest +5V 1.86 mm from hole centre), H1 under the washer/standoff (+5V at 2.54 mm). H3, H4 only GND |
| 4 | Leftover copper | **WARN**: 0 dangling ends, 0 dead vias; 10 duplicate segments in 8 groups; 15 overlapping segments (longest +1V8 F.Cu 3.4 mm at 113.6, 116.6) |
| 5 | Design-rule change log | **WARN**: net class 0.20 / 0.20 mm, but min track width is set to 0.0 mm (DRC will not catch thin tracks); 12 tracks at 0.18 mm, below the 0.20 mm baseline |
| 6 | Thermal / tombstone | **WARN**: no solid zone connections (GND pour on B.Cu only); 7 of 9 0402/0603 passives flagged, C1, C2, R3 with a via-in-pad on the GND pad; worst copper ratio R1 (80) |
| 7 | Polarity / orientation | **WARN**: J1 JST-XH 7P has no pin-1 silk mark. D1/D2 LEDs have cathode marks, U1–U3 and Q1 have pin-1 marks. CPL matches |

## Standing rules (Martin)

| Rule | Main controller v2 | Sensor board v1 |
|---|---|---|
| All components on top | PASS: 82 footprints on F, 0 on B; CPL all top | PASS: 16 on F, 0 on B; CPL all top |
| Version in silkscreen | WARN: "HAMA BEAD SORTER v2 - MAIN CONTROLLER" is on **B.Silkscreen**, not on the component side | WARN: "HAMA SENSOR v1" is on **B.Silkscreen** |
| Jensen raster-J logo | WARN: not present | WARN: not present |
| Design rules ≥ 0.20 mm | WARN: see check 5 | WARN: see check 5 |
| Polarity silk marks | WARN: see check 7 | WARN: see check 7 |
| RF keepout | PASS: U1 keepout on F.Cu + B.Cu, no tracks, vias, pads or zone fill inside; antenna end 0.7 mm from the edge, no overhang | n/a (no radio) |
| Banned parts | WARN: J_USB is HRO TYPE-C-31-M-12 (approved substitute: GCT USB4105-GF-A); J3–J8 are bare 2.54 mm pin headers as cable connectors (list item 22: use keyed, latched connectors for production). No AMS1117/CH340 | PASS: J1 is JST-XH (keyed) |
| ESP32 checklist | Strapping pins IO0 = BOOT button only, IO3/IO45/IO46 unconnected; IO35–IO37 (octal PSRAM on N16R8) unconnected: OK. Native USB on USB-C with USBLC6-2SC6. EN and BOOT buttons present. WARN: no test points at all (no UART0/EN/BOOT/3V3 pads); pre-certified module used | n/a |

## Chip consolidation / DNP / programming (judgement, not evaluated in depth)
- Main: TPS5430 (24 V → 5 V, asynchronous) + TLV62569 (5 V → 3.3 V) + LM66200 power mux. A single synchronous 24 V → 3.3 V buck could remove one stage; worth a price check before ordering.
- Programming: both boards are flashed over the native USB-C (main) — sensor board has no MCU. Recovery on the main board: hold BOOT (SW2) and tap EN (SW1). Check that both buttons can be reached in the enclosure.
