#!/bin/sh
set -eu
cd "$(dirname "$0")/.."
export OPENBLAS_NUM_THREADS=1
node analysis/transformer.mjs > checks/transformer.txt
for task in simulate commutation loop delay feedback overlap insulation audit
do
 python -u analysis/$task.py > checks/$task.txt
 echo "Completed $task"
done
python scripts/figures.py
