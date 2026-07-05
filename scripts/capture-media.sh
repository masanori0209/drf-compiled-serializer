#!/usr/bin/env bash
set -euo pipefail

ROOT="$(cd "$(dirname "$0")/.." && pwd)"
WORK="${ROOT}/.media-build"
IMG_DIR="${ZENN_IMAGES_DIR:?Set ZENN_IMAGES_DIR to the Zenn images directory}"
PYTHON="${ZENN_MEDIA_PYTHON:-python3}"

if ! "$PYTHON" -c "from PIL import Image" 2>/dev/null; then
  VENV="${ROOT}/.media-venv"
  if [[ ! -x "${VENV}/bin/python" ]]; then
    python3 -m venv "$VENV"
    "${VENV}/bin/pip" install -q pillow
  fi
  PYTHON="${VENV}/bin/python"
fi

DEMO_VENV="${ROOT}/.venv"
if [[ ! -x "${DEMO_VENV}/bin/python" ]]; then
  python3 -m venv "$DEMO_VENV"
  "${DEMO_VENV}/bin/pip" install -U pip maturin pytest -q
  PYO3_USE_ABI3_FORWARD_COMPATIBILITY=1 "${DEMO_VENV}/bin/pip" install -e "$ROOT" -q
fi
PY="${DEMO_VENV}/bin/python"

mkdir -p "$WORK" "$IMG_DIR"

sanitize_paths() {
  sed -e "s|${ROOT}|.|g" -e "s|${HOME}|~|g"
}

render_png() {
  local textfile="$1"
  local outfile="$2"
  "$PYTHON" "${ROOT}/scripts/render_terminal_png.py" "$textfile" "$outfile"
}

capture_cprofile() {
  local f="${WORK}/cprofile.txt"
  {
    echo "\$ python scripts/run_cprofile.py --products 5000 --top 8"
    "$PY" "${ROOT}/scripts/run_cprofile.py" --products 5000 --top 8 --output "${WORK}/profile-drf-5000.txt" | sanitize_paths
    echo
    echo "\$ head -n 12 ${WORK}/profile-drf-5000.txt"
    head -n 12 "${WORK}/profile-drf-5000.txt" | sanitize_paths
  } > "$f"
  render_png "$f" "${IMG_DIR}/drf-compiled-serializer-cprofile.png"
}

capture_benchmark() {
  local f="${WORK}/benchmark.txt"
  {
    echo "\$ python scripts/benchmark.py --products 5000 --rounds 5"
    "$PY" "${ROOT}/scripts/benchmark.py" --products 5000 --rounds 5 --output "${WORK}/benchmark-5000.txt"
  } > "$f"
  render_png "$f" "${IMG_DIR}/drf-compiled-serializer-benchmark.png"
}

cd "$ROOT"
if [[ ! -f db.sqlite3 ]]; then
  "$PY" scripts/seed_data.py --products 10000
fi

capture_cprofile
capture_benchmark

echo "created:"
echo "  ${IMG_DIR}/drf-compiled-serializer-cprofile.png"
echo "  ${IMG_DIR}/drf-compiled-serializer-benchmark.png"
