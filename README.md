# PeanutGPS RTK

![Status: In Progress](https://img.shields.io/badge/Status-In_Progress-orange)
![Hardware: v0.1](https://img.shields.io/badge/Hardware-v0.1-blue)

**Compact L1/L5 RTK GNSS add-on for Peanut Controller**

<img src="1_PCB/docs/render/3d_top.png" alt="PeanutGPS RTK top" width="300"/>

## Overview
PeanutGPS is a small GPS breakout board compatible with Peanut Controller, and it supports RTK GPS!

## Features
- Plug-and-Play compatible with Peanut Controller
- Compact **20 × 40 mm** form factor with an onboard chip antenna — no external antenna required
- Abundant interface options:
  - UART & I2C for data communication via Board-to-Board connectors
  - TimePulse (PPS) output for sub-microsecond timing reference
- Support precise positioning via RTK

## Specifications
| Parameter | Value |
|-----------|-------|
| GNSS module | u-blox NEO-F9P-15B (L1+L5) |
| Supply voltage | 3.3 V |
| Host interface | UART + PPS + I2C |
| PCB size | 20 × 40 mm, 4 layers, 0.8 mm |
| Antenna | Antenova Raptor SR4G053 passive chip antenna / External antenna via U.FL option |

## Connectivity
### J1
It is for mechanical supoort & GND pins
### J2 pin map
| Pin | Controller net | GNSS side |
|-----|----------------|-----------|
| 1 | DSHOT8UART6_RX | NEO TXD |
| 2 | DSHOT7UART6_TX | NEO RXD |
| 3 | DSHOT6 | TIMEPULSE (PPS) |
| 15–20 | 3V3_AUX_OUT | VCC, V_BCKP |
| 23 / 24 | I2C1_SDA / I2C1_SCL | NEO I2C (D_SEL open) |
| Earth pins, P1–P4 | GND | GND |


## RF front end and options
| Mode | Fit | Remove |
|------|-----|--------|
| Chip antenna + LNA (default) | R1 | R2, R3 |
| Chip antenna, no LNA | R1, R3 | R2, U2 |
| External passive antenna on U.FL | R2 | R1 |
| External active antenna on U.FL | R2, R5, L4 | R1 (total external gain ≤ 30 dB) |

