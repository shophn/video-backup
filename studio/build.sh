#!/bin/bash
# Rebuild MASTER_MATRIX.xlsx (repo root) from studio/matrix_data.py, then recalculate its formulas if LibreOffice
# and the xlsx skill's recalc.py are present (Excel recalculates on open anyway).
set -euo pipefail
cd "$(dirname "$0")"
python3 -I matrix_data.py > matrix.json
python3 -I build_master_matrix.py matrix.json ../MASTER_MATRIX.xlsx
rm -f matrix.json
R=$(find "$HOME/.claude/skills" -path '*xlsx/scripts/recalc.py' 2>/dev/null | head -1 || true)
if [ -n "$R" ] && command -v soffice >/dev/null 2>&1; then
  python3 "$R" ../MASTER_MATRIX.xlsx 60
else
  echo "built ../MASTER_MATRIX.xlsx (formulas not recalculated here: Excel does it on open)"
fi
