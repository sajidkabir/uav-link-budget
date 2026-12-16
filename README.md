# uav-link-budget
> Try it in your browser: [sajidkabir.com/uav-link-budget](https://sajidkabir.com/uav-link-budget) · Install: `pip install uav-link-budget`

[![CI](https://github.com/sajidkabir/uav-link-budget/actions/workflows/ci.yml/badge.svg)](https://github.com/sajidkabir/uav-link-budget/actions/workflows/ci.yml)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](https://opensource.org/licenses/MIT)
[![Python 3.10+](https://img.shields.io/badge/python-3.10+-blue.svg)](https://www.python.org/)

UAV command and control link budgets in Python: Friis free-space path
loss, EIRP, received power, noise floor, link margin, maximum range,
Fresnel zone clearance, the radio horizon, and Shannon capacity. Pure
standard library, no dependencies, installable from this repo.

## Why this exists

A BVLOS mission lives or dies on its command link, and the link is
still priced by hand in spreadsheets or web calculators. The existing
tooling is not scriptable Python:

- `rf-linkbudget` on PyPI budgets RF circuit cascades (noise figure,
  intermodulation), not a UAV link over a distance.
- `physbound` validates RF numbers against physical limits through
  an MCP server; it is a linter for AI-generated numbers, not a link
  budget library, and it needs Python 3.12, SciPy, and Pint.
- UAVradio (SoftwareX, 2023) implements air-to-ground path loss
  models for research, with numpy and matplotlib, but no margin,
  range, Fresnel, horizon, or EIRP check, and no CLI.
- TH3SEUS and rftools.io are browser calculators: useful once, not
  usable from a mission planner, a CI check, or a SORA evidence pack.

There is no pip-installable, MIT-licensed, tested Python library for
a UAV link budget. This package is that: the budget as functions, a
CLI, and presets for the usual control, telemetry, and video links,
so a mission planner can price the link before the aircraft leaves
the ground.

## Install

```bash
git clone https://github.com/sajidkabir/uav-link-budget.git
cd uav-link-budget
python -m venv .venv
source .venv/bin/activate
pip install -e .
```

## Use

One link, end to end, from the 2.4 GHz control preset:

```bash
$ uav-link-budget budget --preset control-2g4 --distance-m 5000 \
    --tx-height-m 100 --rx-height-m 2
Link budget at 5000 m, 2400 MHz
Preset: 2.4 GHz control link at the EU 100 mW EIRP cap, whip antennas both ends, 1 MHz channel.
  EIRP:               22.00 dBm
  Free-space loss:   114.03 dB
  Received power:    -90.03 dBm
  Noise floor:      -113.98 dBm
  SNR:                23.94 dB
  Sensitivity:      -105.00 dBm
  Link margin:        14.97 dB (required 10 dB)
  Shannon capacity:    7.96 Mbit/s
  Fresnel radius:     12.50 m (midpoint, keep 60% clear)
  Max range:          8859 m at 10 dB margin
  Radio horizon:      47.03 km
  Link closes
```

Maximum range at the required margin, and the EIRP check against the
regional cap:

```bash
$ uav-link-budget range --preset control-2g4
Max range: 8859 m (8.86 km) at 10 dB margin

$ uav-link-budget eirp --freq-mhz 2400 --region EU \
    --tx-power-dbm 20 --tx-gain-dbi 2
EIRP: 22.00 dBm, cap in EU near 2400 MHz: 20.0 dBm
Over the cap by 2.00 dB. Lower the power or the antenna gain.
```

The same link as a JSON report, for pipelines:

```bash
$ uav-link-budget budget --preset control-2g4 --distance-m 5000 --format json
```

Geometry on its own:

```bash
$ uav-link-budget fresnel --freq-mhz 2400 --distance-m 5000 --clearance-m 8
$ uav-link-budget horizon --tx-height-m 100 --rx-height-m 2
$ uav-link-budget capacity --bandwidth-hz 20000000 --snr-db 20
$ uav-link-budget bands --region EU
$ uav-link-budget presets
```

Python API:

```python
from uav_link_budget import LinkSpec, compute_link

spec = LinkSpec(freq_mhz=2400.0, tx_power_dbm=20.0, tx_gain_dbi=2.0,
                rx_gain_dbi=2.0, sensitivity_dbm=-105.0)
result = compute_link(spec, 5000.0, tx_height_m=100.0, rx_height_m=2.0)
result.margin_db      # 14.97
result.max_range_m    # 8859
result.closes         # True
```

## What it computes

| Quantity | Formula | Source |
| --- | --- | --- |
| Free-space path loss | 20 log10(4 pi d f / c) | Friis 1946, ITU-R P.525 |
| EIRP | Pt + Gt - Lt | definition |
| Received power | EIRP - FSPL + Gr - losses | Friis |
| Noise floor | kTB + noise figure | Johnson-Nyquist |
| Link margin | Prx - sensitivity | definition |
| Shannon capacity | B log2(1 + SNR) | Shannon-Hartley |
| Maximum range | closed form from the budget | FSPL inversion |
| Radio horizon | 4.12 (sqrt(ht) + sqrt(hr)) | 4/3 Earth refraction |
| Fresnel radius | sqrt(lambda d1 d2 / (d1 + d2)) | first zone, 60% rule |
| Two-ray loss | d to the fourth beyond crossover | ground reflection |

The 60% Fresnel rule: a path that clears less than 60% of the first
Fresnel zone no longer behaves as free space, and the FSPL term in
the budget stops being honest. The `fresnel` command tests a real
clearance against that rule.

The two-ray ground model is available in the API
(`two_ray_path_loss_db`): inside the crossover distance
4 pi ht hr / lambda it returns the free-space loss, beyond it loss
grows as d to the fourth. It assumes flat, perfectly reflecting
ground and is a planning bound for low-altitude links.

## Presets

Presets are typical starting points, not datasheet values. Each one
states the sensitivity it assumes, so the assumption is visible in
the output. Replace sensitivity, gains, and transmit power with your
own hardware numbers before trusting a margin.

| Preset | Link |
| --- | --- |
| `control-2g4` | 2.4 GHz control, 20 dBm, 2 dBi whips, -105 dBm |
| `telemetry-915` | 915 MHz telemetry, 20 dBm, 2 dBi whips, -110 dBm |
| `telemetry-868` | 868 MHz telemetry, 14 dBm, 2 dBi whips, -110 dBm |
| `video-5g8` | 5.8 GHz video, 20 dBm, 8 dBi ground patch, -90 dBm |

## Honest scope

- Free space is the default path. Terrain, buildings, vegetation,
  rain, and multipath are charged as `extra_loss_db` when the
  operator knows them; the package does not guess them.
- The EIRP caps are planning values from the rules named in the
  table (ETSI EN 300 220 / 328 / 440, FCC Part 15.247). They carry
  conditions the table does not encode, and ERP and EIRP differ by
  2.15 dB. Check the current rule before flying.
- Receiver sensitivity is only as honest as the datasheet figure it
  comes from; it is usually quoted at a stated packet error rate
  and data rate. A margin computed from a wrong sensitivity is a
  wrong margin.
- Shannon capacity is an upper bound, not a promised data rate.
  Real modulation and coding reach a fraction of it.
- This is a planning aid, not a flight authorisation and not legal
  advice. Only the competent authority decides, and only a field
  measurement proves a link.

## Validation

The test suite pins the calculations to published worked examples:

- FSPL at 1 km, 2.4 GHz: 100.05 dB (rftools.io worked example).
- FSPL at 2 km, 5.8 GHz: 113.73 dB, and the received power
  -69.73 dBm for a 20 dBm transmitter with 12 dBi antennas at each
  end (theconverterhub worked example).
- Noise floor for a 1 MHz channel at 290 K: -113.98 dBm (kTB).
- Shannon capacity for 20 MHz at 20 dB SNR: 133.16 Mbit/s.
- Radio horizon for 100 m and 2 m antenna heights: 47.03 km.
- First Fresnel radius at the midpoint of a 5 km, 2.4 GHz path:
  12.50 m.
- Maximum range round-trips: the received power at the computed
  maximum range equals sensitivity plus the required margin.

## Sources

- H. T. Friis, A Note on a Simple Transmission Formula,
  Proc. IRE 34(5):254-256, 1946.
- ITU-R P.525-4, Calculation of free-space attenuation.
- C. E. Shannon, A Mathematical Theory of Communication,
  Bell System Technical Journal, 1948.
- ETSI EN 300 220, EN 300 328, EN 300 440 (licence-exempt caps).
- FCC Part 15.247 (US licence-exempt caps).
