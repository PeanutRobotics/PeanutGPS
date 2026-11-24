# PeanutGPS RTK (patch antenna)

![Status: In Progress](https://img.shields.io/badge/Status-In_Progress-orange)
![Hardware: v0.1P](https://img.shields.io/badge/Hardware-v0.1P-blue)

**Compact L1/L5 RTK GNSS add-on for Peanut Controller, 20 × 20 mm ceramic patch variant**
(branch `RTK_NEO-F9P_GVLB208`; the SR4G053 chip antenna version is on `RTK_NEO-F9P`, the SAM-M10Q board on `sam-m10q`)

<img src="1_PCB/docs/render/3d_iso.png" alt="PeanutGPS RTK patch variant" width="360"/>

## Overview
Stacks on top of Peanut Controller through the same B2B connectors as the PeanutPCBTemplate (20 × 40 mm).
The host gets UART, PPS and I2C from the controller's bottom connector. A Taoglas GVLB208.A stacked
patch (RHCP, L1 + L5) sits on the connector half of the board and feeds the NEO-F9P through a Wi-Fi
rejecting low pass filter and an LNA. A U.FL connector is on board for antenna experiments (0 Ω path select).

Only the antenna differs from `RTK_NEO-F9P`; the rest of the circuit and the RF strip are the same.
Because a patch needs ground under it (a chip antenna needs the opposite), the board is ground on all
four layers, J1 now carries GND, and the feed runs on B.Cu from the pin to the RF strip.

## Specifications
| Parameter | Value |
|-----------|-------|
| GNSS module | u-blox NEO-F9P-15B (GPS/QZSS L1C/A+L5, Galileo E1+E5a, BeiDou B1I+B2a, GLONASS L1OF, NavIC L5) |
| RTK | rover or fixed base, RTCM 3.3 / SPARTN in |
| Antenna | Taoglas GVLB208.A passive RHCP stacked ceramic patch, 20 × 20 × 8.8 mm, 16 g, single feed pin; datasheet (70 × 70 mm ground): efficiency 50 %, peak gain 1.5 dBi (L1) / 0.4 dBi (L5), axial ratio 4.1 dB |
| RF front end | pi match placeholder (0 Ω) → Mini-Circuits LFCG-1700+ (DC–1700 MHz LPF) → Infineon BGA525N6 LNA (≈19 dB, NF 0.7 dB) |
| Supply | 3V3_AUX_OUT from the controller, ≈ 140 mA peak |
| Host interface | UART + PPS + I2C |
| PCB | 20 × 40 mm, 4 layers, 0.8 mm (outer prepregs 0.1 mm, εr 4.1 → RF 0.16 mm / 0.25 mm gap on F.Cu and B.Cu) |
| Height above the board | ≈ 8.8 mm (patch) |

## Connectivity
| Connector | Position | Part | Mates | Use |
|-----------|----------|------|-------|-----|
| J1 | (100, 53.5) 180° B.Cu | Molex 55650-0488 plug | controller J2 | GND only (Earth pins + hold-downs) |
| J2 | (100, 86.5) 180° B.Cu | Molex 54363-0489 receptacle | controller J3 | signals and power below |
| J3 | top, RF strip | Hirose U.FL-R-SMT-1 | external antenna | fit R2, remove R1 |

The board always sits at the top of the stack (both B2B connectors on the bottom side).

### J2 pin map (pin numbers of the controller's own J4)
| Pin | Controller net | GNSS side | Controller MCU |
|-----|----------------|-----------|----------------|
| 1 | DSHOT8UART6_RX | NEO TXD | PF1 = **UART9_RX** (AF7) |
| 2 | DSHOT7UART6_TX | NEO RXD | PF0 = **UART9_TX** (AF7) |
| 3 | DSHOT6 | TIMEPULSE (PPS) | PA5 = TIM2_CH1 (AF1, 32-bit input capture) |
| 15–20 | 3V3_AUX_OUT | VCC, V_BCKP | — |
| 23 / 24 | I2C1_SDA / I2C1_SCL | NEO I2C (D_SEL open) | PE6 / PH9, 10 kΩ pull-ups on controller |
| Earth pins, P1–P4 | GND | GND | — |

The controller labels PF0/PF1 "UART6", but on the STM32N657 these pins are UART9 (ST pin data):
firmware must use UART9. Corrections (RTCM) can go in on the same UART, or on I2C1.

## RF front end and options
```
AE1 GVLB208.A ─(B.Cu feed)─ L1∥(NF) ─ R8 0Ω ─ L2∥(NF) ─ FL1 LFCG-1700+ ─ C2 1nF ─┬─ L3 10nH ─ U2 BGA525N6 ─┬─ R1 0Ω ─┬─ RF_IN (U1)
                                                                                 └─ R3 0Ω (NF, LNA bypass) ─┘         │  D3 ESD
J3 U.FL ──────────────────────────────────────────────────────────────────────────────────────── R2 0Ω (NF) ───────┘
VCC_RF ─ R4 10Ω ─ U2 VCC (CTRL1 = GND, CTRL2 = LNA_EN → high gain, off in software backup)
VCC_RF ─ R5 10Ω (NF) ─ L4 47nH (NF) ─ J3   (bias for an active antenna)
```
| Mode | Fit | Remove |
|------|-----|--------|
| Patch + LNA (default) | R1, R8 | R2, R3 |
| Patch, no LNA | R1, R3 | R2, U2 |
| External passive antenna on U.FL | R2 | R1 |
| External active antenna on U.FL | R2, R5, L4 | R1 (total external gain ≤ 30 dB) |

- The patch is a 50 Ω part, so the pi match starts as a 0 Ω link (R8) with both shunts open.
  Taoglas specifies a 70 × 70 mm ground; on this 20 × 40 mm board it will detune, so **measure S11
  at the R8 pads with a VNA** and fit L1/L2 or replace R8 as needed.
- Patch layout (datasheet section 4.3): feed pin hole Ø1.0 mm, top pad Ø1.2 mm, bottom pad Ø2.2 mm,
  copper clearance Ø3.0 mm on F.Cu and inner layers and Ø3.5 mm on B.Cu; ground everywhere else under
  the body. The feed leaves the pin on B.Cu (grounded coplanar over In2, fenced by GND vias) and comes
  up through a via at the patch edge into R8. A 2 mm grid of GND vias ties the four ground layers under the patch.
- GPS L5 is pre-operational: enable `CFG-SIGNAL-GPS_L5_ENA` and send the L5 health override
  (u-blox GPS L5 configuration app note UBX-21038688) or the receiver ignores GPS L5.

## Assembly
- Reflow everything else first, then fix the patch with its 3M 9077 tape and hand-solder the feed pin
  from the bottom (Taoglas: 360–380 °C, 3–4 s).
- The pin sticks out ≈ 0.4–0.6 mm below the board, right above controller parts R4, C72 and C76
  (2.0 mm stack gap). Trim the pin and keep the solder joint low.

## Indicators and test pads
| Item | Meaning |
|------|---------|
| D1 green (west edge) | 3V3 present |
| D2 yellow (east edge) | PPS |
| TP1 / TP2 (bottom) | RESET_N / SAFEBOOT_N, reachable when the board is off the stack |

## Not verified yet
- Antenna match and axial ratio on a 20 × 40 mm ground (datasheet numbers are for 70 × 70 mm); RTK fix rate.
- Weight: the patch alone is 16 g (the SR4G053 variant is much lighter).
- Coupling from the controller's Wi-Fi into the LNA (LFCG-1700+ gives ≥ 20 dB at 2.4 GHz, ≥ 35 dB at 5 GHz by spec).
- Infineon ESD0P2RF-02LS part number for D3 (0201 footprint) — check availability before ordering.
- Top pad annular ring is 0.1 mm (Taoglas footprint); confirm the fab accepts it.
- The board is a plain 20 × 40 mm rectangle (template outline): it covers the controller's J5 CSI connector.
- The patch and NEO-F9P 3D models are simplified boxes for the 3D view only
  (`PeanutGPS_RTK.3dshapes/GVLB208.A.wrl`, `NEO-F9P.wrl`), not vendor models.

## Design files
`1_PCB/tools` generates everything from `design.py` (same flow as PeanutShell_USBC):
```
python tools/gen_sch.py                                        # symbols, footprints, schematic
"C:/Program Files/KiCad/10.0/bin/python.exe" tools/gen_pcb.py  # placement, routing, zones, mating check
python tools/drc.py                                            # DRC + schematic parity
python tools/render.py                                         # layer images in docs/render
```
Outputs: [schematic PDF](1_PCB/docs/PeanutGPS_RTK_schematic.pdf), BOM (`1_PCB/docs/bom.csv`),
renders in `1_PCB/docs/render`. Current state: ERC 0, DRC 0 violations / 0 unconnected / 0 parity,
J1/J2 pads match the controller's J1/J4 by position, number and net.
Datasheets are in `5_Documents`.
