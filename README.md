# PeanutGPS RTK (Patch Antenna)

![Status: In Progress](https://img.shields.io/badge/Status-In_Progress-orange)
![Hardware: v0.1P](https://img.shields.io/badge/Hardware-v0.1-blue)

**Compact L1/L5 RTK GNSS add-on for Peanut Controller, 20 × 20 mm ceramic patch variant**

<img src=".img/peanutgps_rtk_patch.png" alt="PeanutGPS RTK patch variant" width="360"/>

## Overview
PeanutGPS is a small GPS breakout board compatible with Peanut Controller, and it supports RTK GPS!

## Features
- Plug-and-Play compatible with Peanut Controller
- Compact **20 × 40 mm** board with an onboard L1/L5 ceramic patch and a U.FL connector for an optional external antenna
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
| Onboard antenna | Taoglas GVLB208.A passive RHCP L1/L5 stacked ceramic patch (20 × 20 × 8.8 mm, 16 g) |

## Connectivity
### J1
It is for mechanical support & GND pins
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
The onboard patch feeds the NEO-F9P through a matching network, the LFCG-1700+ low-pass filter, and the BGA525N6 LNA. The U.FL connector (J3) provides a direct path to the receiver when selected.

| Antenna mode | Fit | Leave unpopulated or remove |
|--------------|-----|-----------------------------|
| Onboard patch with LNA (default) | R1, R8, U2 | R2, R3, R5, L4 |
| Onboard patch with LNA bypass | R1, R3, R8 | R2, U2, R5, L4 |
| External passive L1/L5 antenna | R2 | R1, R5, L4 |
| External active L1/L5 antenna with onboard bias | R2, R5, L4 | R1 |