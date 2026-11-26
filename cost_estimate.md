# Evenhand cost estimate: what is priced and what is not

Status on 24 November 2026: **not closed**. This note lists every parts line that has a price, where the price came from, and what is still missing. It is a parts estimate for one hand-built machine. It is not a production cost.

## Headline

| Quantity | Low | High |
|---|---|---|
| Parts priced so far, one machine, before delivery | £14.24 | £15.10 |
| The same parts delivered to the UK (consolidated air freight, taxes included by the forwarder) | £24.45 | £32.83 |
| Delivered figure as a share of the £69 target price | 35% | 48% |

- 30 parts lines have a price. 19 use a listed supplier price that we read; 11 rest on our own estimates or on a stand-in product.
- 9 further parts have no quote at all (listed below).
- Nothing is included for labour, assembly, testing, packaging, tooling, warranty, compliance or overheads.
- The delivered figure assumes the added parts stay within the freight weight band of the baseline parcel, and it excludes postage inside China. Both are unknown.

So the figures above are neither a complete cost nor a proven lower bound. They show only what the priced lines add up to.

## Basis

- Quantity: one machine, single-unit purchase. Where a supplier sells only in packs, the table uses the cost of the quantity consumed by one machine.
- Prices: Chinese wholesale listings (1688, Alibaba, LCSC) read on 3 and 4 November 2026. They are listing prices, not checkout prices, and several listings do not fix the exact variant.
- Exchange rates: Bank of England spot rates for 30 October 2026, £1 = CNY 8.9132 and £1 = USD 1.3397.
- Printed plastic is costed by the grams used, not by the reel bought.
- Sums are made at full precision and rounded at the end.

## A. Baseline rig: 26 lines, CNY 80.03 = £8.98

"Read" means a listed price we read. "Estimate" means our own figure or the price of a stand-in product.

| ID | Part | Qty | Cost per machine (CNY) | Basis |
|---|---|---|---|---|
| B01 | 8 mm × 150 mm steel shaft | 1 | 4.12 | Read |
| B02 | 608-2RS bearing | 2 | 0.36 | Read |
| B03 | Rubber O-ring | 2 | 0.60 | Estimate |
| B04 | M3 screws, 10–12 mm | 12 | 0.24 | Read (midpoint of a listed range) |
| B05 | M3 brass heat-set inserts | 12 | 0.90 | Read (midpoint of a listed range) |
| B06 | M2 × 10 screws for the controller board | 4 | 1.20 | Estimate |
| B07 | Shaft coupling, collars, washers | 1 set | 6.70 | Estimate |
| B08 | M2.5 nylon screws | 2 | 0.60 | Estimate |
| E01 | Pico-compatible microcontroller board | 1 | 8.30 | Read |
| E02 | Pin headers | 1 set | 0.90 | Estimate |
| E03 | 28BYJ-48 stepper motor with driver (drum) | 1 | 1.80 | Read |
| E04 | SG92R servo (exit gate) | 1 | 4.90 | Read |
| E05 | 3 mm infrared emitter and receiver pair | 2 | 0.80 | Read (midpoint of a listed range) |
| E07 | KW12 microswitch | 3 | 0.78 | Read |
| E08 | USB-C 5 V input board | 1 | 0.85 | Read |
| E10 | Push button | 1 | 0.30 | Estimate |
| E11 | USB-C cable, 1 m | 1 | 2.80 | Read |
| E12 | Jumper wire set | 1 box | 9.50 | Estimate |
| E13 | Power switch | 1 | 0.30 | Estimate |
| E14 | Feed motor | 1 | 8.50 | Read |
| E15 | DC motor driver board | 1 | 2.20 | Read |
| E17 | Protection, decoupling, connectors, harness | 1 set | 6.00 | Estimate |
| E18 | 5 V USB-C mains adapter, UK plug | 1 | 5.00 | Read |
| MAT1 | PETG filament, opaque | 400 g (estimated) | 6.80 | Read (price per kg) |
| MAT2 | PETG filament, translucent | 100 g (estimated) | 3.18 | Estimate (stand-in product) |
| MAT3 | TPU 95A filament | 30 g (estimated) | 2.40 | Estimate (stand-in product, USD 12 per kg) |
| | **Total** | | **80.03** | 15 read, 11 estimates |

The 11 estimated lines make up CNY 31.68 of the 80.03, about 40%.

## B. Additions for the current design: 4 lines, £5.26 to £6.13

| ID | Part | Qty | Low | High | Basis |
|---|---|---|---|---|---|
| R01 | Slim NEMA 17 stepper motor | 1 | £2.09 | £2.09 | Read, one usable quote (USD 2.80) |
| R02 | TMC2209 stepper driver module | 1 | £2.47 | £2.99 | Read, two quotes (USD 3.31 and 4.00) |
| R06 | Type 130 DC motor | 1 | £0.34 | £0.34 | Read, one quote, sold in twos |
| R09 | Hall-effect sensor | 1 | £0.36 | £0.71 | Read, two quotes (USD 0.4823 and 0.9539) |
| | **Total** | | **£5.26** | **£6.13** | |

## C. Parts with no quote yet: 9 lines

| ID | Part | Why there is no price |
|---|---|---|
| R03 | Printed 15-tooth pinion and 60-tooth ring gear | Print weight not yet known |
| R04 | 20 mm driven pinch roller with silicone tyre | Width, bore and tyre not yet specified |
| R05 | 8 mm idler pinch roller | Not yet specified |
| R07 | Drive belt (O-ring) for the pinch roller | Length and section not yet specified |
| R08 | Leaf spring for the idler roller | Not yet specified |
| R10 | Homing magnet | Size and grade not yet chosen |
| R11 | 6 mm steel balls, 24 | Listing price not tied to the exact item |
| R12 | Hollow M8 pivot | Not yet specified |
| R13 | Two-core flexible cable | Gauge and length not yet specified |

Also unpriced: any extra fasteners, connectors and printed structure that the current design adds to the baseline.

## D. Delivery

Two freight forwarders publish door-to-door prices from China to the UK that they state include taxes. For a 1 kg to 1.5 kg parcel these come to CNY 91 to CNY 158, which is £10.21 to £17.73. Neither price has been confirmed at checkout, and the parcel has not been weighed.

## E. Totals

| | Low | High |
|---|---|---|
| A. Baseline parts | £8.98 | £8.98 |
| B. Additions | £5.26 | £6.13 |
| **Parts priced so far (A + B)** | **£14.24** | **£15.10** |
| D. Delivery of the baseline parcel | £10.21 | £17.73 |
| **Priced parts delivered (A + B + D)** | **£24.45** | **£32.83** |
| C. Unquoted parts | not known | not known |
| Labour, packaging, compliance, overheads | not included | not included |

Check: 80.02512727 ÷ 8.9132 = 8.9783; 8.9783 + 5.2593 = 14.24; 8.9783 + 6.1264 = 15.10; (80.02512727 + 91) ÷ 8.9132 + 5.2593 = 24.45; (80.02512727 + 158) ÷ 8.9132 + 6.1264 = 32.83; 24.45 ÷ 69 = 0.354; 32.83 ÷ 69 = 0.476.

## What this does not show

- It is not a production cost. A batch would buy at different prices and would add labour, packaging, testing and compliance.
- It does not show that the machine can be built for any particular price. Nine parts are unpriced and eleven priced lines are estimates.
- The original working files behind this note are in Chinese and are not part of this pack. This note is their English summary.
