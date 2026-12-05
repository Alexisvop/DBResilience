#!/usr/bin/env bash
# All identifiers and balances are synthetic. Repeating this demo never resets balances.
set -euo pipefail
cd -- "$(dirname -- "$0")/.."
cli=(.venv/bin/dbresilience)
"${cli[@]}" seed
"${cli[@]}" transfer 1 2 12345 11111111-1111-4111-8111-111111111111
"${cli[@]}" transfer 1 2 12345 11111111-1111-4111-8111-111111111111
"${cli[@]}" inspect-transfer 11111111-1111-4111-8111-111111111111
"${cli[@]}" balances
"${cli[@]}" verify-integrity
