#!/bin/bash
# Automatyczne sprawdzenie całej aplikacji jedną komendą (z folderu głównego projektu):
#     bash scripts/checks/check_all.sh
# 1) testy backendu (baza budowana od zera, API, model oceny, algorytmy, testy systemowe),
# 2) budowanie frontendu (wykrywa błędy w kodzie React: złe importy, błędy składni).
set -e
cd "$(dirname "$0")/../.."
NODE=$(command -v node || echo "$HOME/.nvm/versions/node/v26.13.1/bin/node")

echo "== 1/2 Testy backendu (ok. 2–3 min) =="
(cd backend && .venv/bin/python -m pytest -q)

echo "== 2/2 Budowanie frontendu =="
(cd frontend && "$NODE" node_modules/vite/bin/vite.js build --outDir /tmp/elevenfold-check-build --emptyOutDir > /dev/null && echo "frontend: OK")

echo "== Wszystko OK =="
