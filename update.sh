#!/bin/sh
# Each source may fail on its own: the last good data stays. Build and verify must pass.
# JW_BUDGET is the most JustWatch calls a step may make in one run.
JW_BUDGET=90 python3 charts.py || echo "charts kept"
JW_BUDGET=30 python3 netflix10.py || echo "netflix top 10 kept"
JW_BUDGET=12 python3 pakistan.py || echo "pakistan kept"
JW_BUDGET=45 python3 library.py || echo "library kept"
set -e
python3 build.py | head -2
python3 verify.py
