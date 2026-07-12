# PeanutGPS

![Status: In Progress](https://img.shields.io/badge/Status-In_Progress-orange)
![Hardware: v0.1](https://img.shields.io/badge/Hardware-v0.1-blue)

**Compact GNSS module for Peanut Controller**

<img src=".img/peanutgps.jpg" alt="PeanutGPS board" width="500"/>

## Overview
PeanutGPS is a small GPS breakout board compatible with Peanut Controller.

## Features
- Plug-and-Play compatible with Peanut Controller
- Compact **20 × 40 mm** form factor with an onboard ceramic patch antenna — no external antenna required
- Abundant interface options:
  - Board-to-Board connectors for Penaut Controller
  - 1.27mm pin header
- **TimePulse (PPS)** output for sub-microsecond timing reference

## Specifications
| Parameter | Value |
|-----------|-------|
| GNSS module | Varies by versions |
| Supply voltage | 3.3 V |
| Host interface | Varies by versions |
| PCB size | 20 × 40 mm |

## Connectivity
| Parameter | Value |
|-----------|-------|
| Board-to-Board connectors | 2× Molex SlimStack 543630489 |
| Breakout header | 1×5 pin, 1.27 mm pitch |

### Breakout header (1×5, 1.27 mm pitch)
| Pin | Signal | Description |
|-----|--------|-------------|
| 1 | TIMEPULSE | PPS output from the GNSS module |
| 2 | UART_TX | Module TX → connect to host RX |
| 3 | UART_RX | Module RX → connect to host TX |
| 4 | GND | Ground |
| 5 | +3.3 V | Supply input |

### Board-to-Board connectors
Refer to the schematic for the pin map

## Versions
- SAM-M10Q