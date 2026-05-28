#!/usr/bin/env bash
# report.md 已写好 → build-tex → build-pdf
set -euo pipefail
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
cd "$ROOT"
PKG="${1:?usage: scripts/md2tex.sh outputs/<pdf_stem>}"
python -m article_scholar.cli build-tex "$PKG"
python -m article_scholar.cli build-pdf "$PKG"
