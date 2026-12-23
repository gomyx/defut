#!/bin/sh
# runs the example and compares it with the stored report
cd "$(dirname "$0")/.." || exit 2
( python3 wake.py --list; python3 wake.py nas -n
) 2>&1 | diff - tests/expected.txt && echo ok
