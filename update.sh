#!/bin/sh
# Each source may fail on its own: the last good data stays. Build and verify must pass.
python3 charts.py || echo "charts kept"
python3 library.py || echo "library kept"
python3 netflix10.py || echo "netflix top 10 kept"
python3 pakistan.py || echo "pakistan kept"
set -e
python3 build.py | head -2
python3 verify.py
