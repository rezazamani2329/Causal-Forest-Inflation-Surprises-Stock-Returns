#!/bin/bash
# Convert code/NN_*.py (jupytext percent format) and code/NN_*.R into executed notebooks in notebooks/.
# Usage: code/make_notebooks.sh 01 02 ...   (run from the repo root)
set -e
cd "$(dirname "$0")/.."
mkdir -p notebooks
for n in "$@"; do
  for f in code/${n}_*.py code/${n}_*.R; do
    [ -e "$f" ] || continue
    b=$(basename "${f%.*}")
    if [[ $f == *.R ]]; then k=ir-grf; else k=paper3; fi
    .venv/bin/jupytext --to ipynb --set-kernel $k -o notebooks/$b.ipynb "$f"
    .venv/bin/jupyter nbconvert --to notebook --execute --inplace --ExecutePreprocessor.timeout=-1 notebooks/$b.ipynb
  done
done
