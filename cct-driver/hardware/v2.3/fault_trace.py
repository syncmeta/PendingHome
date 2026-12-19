"""Decode one armed EVT fault capture. Times are digital observations only."""
import argparse
import csv
import json
import math

BRANCH = [f"TP{113+10*i}" for i in range(6)]
SIGNALS = BRANCH + ["TP203", "TP202"]


def analyze(source):
    reader = csv.DictReader(source)
    fields = reader.fieldnames or []
    if len(set(fields)) != len(fields) or not set(["time_s", *SIGNALS]) <= set(fields):
        raise ValueError("Require unique time_s, " + ", ".join(SIGNALS))
    first = {}
    previous = None
    rebound = False
    for row in reader:
        t = float(row["time_s"])
        if not math.isfinite(t) or (previous is not None and t <= previous):
            raise ValueError(f"Invalid time at line {reader.line_num}")
        if None in row or any(row[key] not in ("0", "1") for key in SIGNALS):
            raise ValueError(f"Invalid digital sample at line {reader.line_num}")
        if previous is None and any(row[key] != "1" for key in SIGNALS):
            raise ValueError("Need a healthy armed pre-trigger sample")
        for key in SIGNALS:
            if row[key] == "0":
                first.setdefault(key, t)
        rebound |= "TP202" in first and row["TP202"] == "1"
        previous = t
    if previous is None:
        raise ValueError("Empty trace")
    off = first.get("TP202")
    shared = first.get("TP203")
    earliest = min((first[k] for k in BRANCH if k in first), default=None)
    channels = [i+1 for i,k in enumerate(BRANCH) if k in first and first[k] == earliest]
    flags = []
    if not channels:
        flags.append("no_branch_edge")
    if len(channels) > 1:
        flags.append("simultaneous_branches")
    if shared is None:
        flags.append("no_shared_edge")
    if off is None:
        flags.append("no_disable_edge")
    if rebound:
        flags.append("enable_returned")
    if off is not None and earliest is not None and off <= earliest:
        flags.append("branch_not_before_disable")
    if shared is not None and earliest is not None and shared < earliest:
        flags.append("shared_before_branch")
    if off is not None and shared is not None and off < shared:
        flags.append("disable_before_shared")
    return dict(first_low_s=first, earliest_channels=channels, flags=flags,
                shared_to_disable_us=None if shared is None or off is None else round((off-shared)*1e6, 4),
                observed_after_disable_ms=None if off is None else round((previous-off)*1000, 4))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("capture")
    args = parser.parse_args()
    with open(args.capture, encoding="utf-8-sig", newline="") as stream:
        print(json.dumps(analyze(stream), indent=2))
