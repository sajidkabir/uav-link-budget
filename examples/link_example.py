"""Price a 2.4 GHz control link and a 5.8 GHz video link.

Run from the repo root after `pip install -e .`:
    python examples/link_example.py
"""

from uav_link_budget import LinkSpec, compute_link, preset

control = preset("control-2g4")
result = compute_link(control, 5000.0, tx_height_m=100.0, rx_height_m=2.0)
print("2.4 GHz control link at 5 km:")
print(f"  received {result.received_dbm:.2f} dBm, "
      f"margin {result.margin_db:.2f} dB, "
      f"max range {result.max_range_m:.0f} m, "
      f"closes: {result.closes}")

video = preset("video-5g8")
result = compute_link(video, 1000.0, tx_height_m=100.0, rx_height_m=2.0)
print("5.8 GHz video link at 1 km:")
print(f"  received {result.received_dbm:.2f} dBm, "
      f"margin {result.margin_db:.2f} dB, "
      f"Shannon {result.shannon_mbps:.1f} Mbit/s, "
      f"closes: {result.closes}")

# The same control link built by hand, no preset.
hand = LinkSpec(freq_mhz=915.0, tx_power_dbm=20.0, tx_gain_dbi=2.0,
                rx_gain_dbi=2.0, sensitivity_dbm=-110.0,
                bandwidth_hz=250_000.0)
result = compute_link(hand, 10_000.0)
print("915 MHz telemetry link at 10 km:")
print(f"  received {result.received_dbm:.2f} dBm, "
      f"margin {result.margin_db:.2f} dB, "
      f"max range {result.max_range_m:.0f} m, "
      f"closes: {result.closes}")
