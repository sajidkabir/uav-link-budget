# Changelog

All notable changes to this project are documented here. The format
follows [Keep a Changelog](https://keepachangelog.com/), and versions
follow [Semantic Versioning](https://semver.org/).

## [0.1.0] - 2026-11-23

### Added

- Full UAV link budget from one spec: Friis free-space path loss,
  EIRP, received power, noise floor (kTB plus noise figure), SNR,
  link margin against receiver sensitivity, Shannon capacity, and
  maximum range solved in closed form at the required margin.
- Geometry: first Fresnel zone radius at any point along the path
  with the 60% clearance rule, and the radio horizon for two antenna
  heights (4/3 Earth refraction).
- Two-ray ground reflection model in the API, free space inside the
  crossover distance and d to the fourth beyond it.
- Licence-exempt band table (EU and US) with EIRP caps and the rule
  each cap comes from, plus an `eirp` command that checks a link
  against the cap for its band and region.
- Four starting-point presets (control-2g4, telemetry-915,
  telemetry-868, video-5g8) with their assumed sensitivities stated
  in the output.
- CLI: `budget`, `range`, `fresnel`, `horizon`, `capacity`, `bands`,
  `presets`, `eirp`; text and JSON output for `budget` and `range`.
  A budget that does not close exits 1, missing values exit 2.
