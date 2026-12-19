#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
work=$(mktemp -d)
python3 check.py
python3 monitor_test.py
python3 verify-control.py
/usr/bin/python3 verify-layout.py
g++ -std=c++17 -O2 -Wall -Wextra -Werror ../../firmware/tests/driver-v4.cpp -o "$work/driver"
"$work/driver"
g++ -std=c++17 -O2 -Wall -Wextra -Werror ../../firmware/tests/pwm-v4.cpp -o "$work/pwm"
"$work/pwm"
kicad-cli sch erc --exit-code-violations -o "$work/erc.rpt" power4.kicad_sch
kicad-cli pcb drc --exit-code-violations --schematic-parity -o "$work/pcb.rpt" power4.kicad_pcb
grep -F 'Found 0 DRC violations' "$work/pcb.rpt"
grep -F 'Found 0 Footprint errors' "$work/pcb.rpt"
if grep '^\[' "$work/pcb.rpt" | grep -v '^\[unconnected_items\]'; then
  echo 'Unexpected PCB issue' >&2
  exit 1
fi
echo "Connectivity review only. Reports in $work"
grep -F "Found 0 unconnected pads" "$work/pcb.rpt"
