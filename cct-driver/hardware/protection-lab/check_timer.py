"""First-order RC sensitivity study. No eFuse, MOSFET or power-supply model."""
import csv
import itertools
import math
from pathlib import Path

with Path(__file__).with_name("bom.csv").open() as f:
    values = {r["Reference"]: r["Value"] for r in csv.DictReader(f)}
for ref, expected in {"R6": "1k", "R7": "47k 1%", "C5": "2u2 16V X7R",
                      "C4": "22n X7R", "R1": "4k99 1%"}.items():
    if values[ref] != expected:
        raise ValueError(f"{ref} changed, revisit model")


def charge_time(v_initial, v_final, threshold, resistance, capacitance):
    assert v_initial < threshold < v_final
    return resistance * capacitance * math.log((v_final - v_initial) / (v_final - threshold))


ramp = 20.8e3 * 24 * 22e-9
nominal = charge_time(0, 3.3, 0.56 * 3.3, 47e3, 2.2e-6)
startup, dropout = [], []
for supply, ratio, resistance, cap, leakage in itertools.product(
    (3.0, 3.6), (0.50, 0.625), (46530, 47470), (1.32e-6, 2.64e-6), (-5e-6, 5e-6)
):
    final = supply + resistance * leakage
    trigger = supply * ratio
    # PG high: saturated Q1 through R6. PG lost: release the clamp.
    clamped = (final * 1000 + 0.2 * resistance) / (1000 + resistance)
    assert clamped < 0.28 * supply
    startup.append(charge_time(0, final, trigger, resistance, cap))
    dropout.append(charge_time(clamped, final, trigger, resistance, cap))
    # RUN held low for 1 s even with Q1 off.
    residual = resistance * leakage
    reset = residual + (supply - residual) * math.exp(-1 / (resistance * cap))
    assert reset < 0.28 * supply
assert ramp < min(startup)
print(f"Nominal output ramp {ramp*1000:.1f} ms, timeout {nominal*1000:.1f} ms")
for label, times in [("No PG at start", startup), ("PG lost", dropout)]:
    print(f"{label}: {min(times)*1000:.1f} to {max(times)*1000:.1f} ms")
