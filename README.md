# PeanutGPS RTK

![Status: In Progress](https://img.shields.io/badge/Status-In_Progress-orange)
![Hardware: v0.1](https://img.shields.io/badge/Hardware-v0.1-blue)

**Compact L1/L5 RTK GNSS add-on for Peanut Controller** (branch `RTK_NEO-F9P`; the SAM-M10Q board lives on `sam-m10q`)

<img src="1_PCB/docs/render/3d_top.png" alt="PeanutGPS RTK top" width="300"/>

## Overview
Stacks on top of Peanut Controller through the same B2B connectors as the PeanutPCBTemplate (20 × 40 mm).
The host gets UART, PPS and I2C from the controller's bottom connector; the onboard chip antenna feeds
the NEO-F9P through a Wi-Fi rejecting low pass filter and an LNA. A U.FL connector is on board for
antenna experiments (0 Ω path select).

## Specifications
| Parameter | Value |
|-----------|-------|
| GNSS module | u-blox NEO-F9P-15B (GPS/QZSS L1C/A+L5, Galileo E1+E5a, BeiDou B1I+B2a, GLONASS L1OF, NavIC L5) |
| RTK | rover or fixed base, RTCM 3.3 / SPARTN in; 1 cm + 1 ppm CEP (datasheet, patch antenna) |
| Antenna | Antenova Raptor SR4G053 passive chip antenna (16 × 8 mm), U.FL option |
| RF front end | pi match → Mini-Circuits LFCG-1700+ (DC–1700 MHz LPF) → Infineon BGA525N6 LNA (≈19 dB, NF 0.7 dB) |
| Supply | 3V3_AUX_OUT from the controller, ≈ 140 mA peak |
| Host interface | UART + PPS + I2C |
| PCB | 20 × 40 mm, 4 layers, 0.8 mm (F.Cu–In1 prepreg 0.1 mm, εr 4.1 → RF 0.16 mm / 0.25 mm gap) |

## Connectivity
| Connector | Position | Part | Mates | Use |
|-----------|----------|------|-------|-----|
| J1 | (100, 53.5) 180° B.Cu | Molex 55650-0488 plug | controller J2 | mechanical only, no net |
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
AE1 SR4G053 ─ L1∥ ─ C1 ─ L2∥(NF) ─ FL1 LFCG-1700+ ─ C2 1nF ─┬─ L3 10nH ─ U2 BGA525N6 ─┬─ R1 0Ω ─┬─ RF_IN (U1)
                                                             └─ R3 0Ω (NF, LNA bypass) ─┘         │  D3 ESD
J3 U.FL ──────────────────────────────────────────────────────────────────────── R2 0Ω (NF) ───────┘
VCC_RF ─ R4 10Ω ─ U2 VCC (CTRL1 = GND, CTRL2 = LNA_EN → high gain, off in software backup)
VCC_RF ─ R5 10Ω (NF) ─ L4 47nH (NF) ─ J3   (bias for an active antenna)
```
| Mode | Fit | Remove |
|------|-----|--------|
| Chip antenna + LNA (default) | R1 | R2, R3 |
| Chip antenna, no LNA | R1, R3 | R2, U2 |
| External passive antenna on U.FL | R2 | R1 |
| External active antenna on U.FL | R2, R5, L4 | R1 (total external gain ≤ 30 dB) |

- Match values (L1 5.6 nH shunt, C1 1.8 pF series) are Antenova's EVB values on an 85 × 36 mm board.
  This board has only ≈ 20 × 20 mm of ground, so **retune L1/C1/L2 with a VNA** before judging the antenna.
- The antenna clearance (Y 50–69.5) has no copper on any layer except J1's pads; J1 is not connected so
  it adds no ground there. The controller board still sits 2 mm below.
- GPS L5 is pre-operational: enable `CFG-SIGNAL-GPS_L5_ENA` and send the L5 health override
  (u-blox GPS L5 configuration app note UBX-21038688) or the receiver ignores GPS L5.

## Indicators and test pads
| Item | Meaning |
|------|---------|
| D1 green (west edge) | 3V3 present |
| D2 yellow (east edge) | PPS |
| TP1 / TP2 (bottom) | RESET_N / SAFEBOOT_N, reachable when the board is off the stack |

## Not verified yet
- Antenna performance on this ground plane (expect detuning, worst at L5) and RTK fix rate with a linear chip antenna.
- Coupling from the controller's Wi-Fi into the LNA (LFCG-1700+ gives ≥ 20 dB at 2.4 GHz, ≥ 35 dB at 5 GHz by spec).
- Infineon ESD0P2RF-02LS part number for D3 (0201 footprint) — check availability before ordering.
- The board is a plain 20 × 40 mm rectangle (template outline): it covers the controller's J5 CSI connector.
- The NEO-F9P 3D model is a simplified box for the 3D view only (`PeanutGPS_RTK.3dshapes/NEO-F9P.wrl`),
  not a vendor model; the SR4G053 has no 3D model.

## Design files
`1_PCB/tools` generates everything from `design.py` (same flow as PeanutShell_USBC):
```
python tools/gen_sch.py                                        # symbols, footprints, schematic
"C:/Program Files/KiCad/10.0/bin/python.exe" tools/gen_pcb.py  # placement, routing, zones, mating check
python tools/drc.py                                            # DRC + schematic parity
python tools/render.py                                         # layer images in docs/render
```
Outputs: [schematic PDF](1_PCB/docs/PeanutGPS_RTK_schematic.pdf), [BOM](1_PCB/docs/bom.csv),
renders in `1_PCB/docs/render`. Current state: ERC 0, DRC 0 violations / 0 unconnected / 0 parity,
J1/J2 pads match the controller's J1/J4 by position, number and net.
Datasheets are in `5_Documents`.
