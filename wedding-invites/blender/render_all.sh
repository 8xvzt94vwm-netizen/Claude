#!/bin/bash
# Renders every picture the invite uses (needs: pip install bpy). RAW = output folder, PY = python with bpy
cd "$(dirname "$0")"; PY=${PY:-python3}
$PY doors.py; $PY garden.py; for e in kalash havan mandap garland corner plaque lantern heart ring bells; do $PY emblems.py $e; done; $PY curtain.py; for l in hills frame altar; do $PY divine.py $l; done
