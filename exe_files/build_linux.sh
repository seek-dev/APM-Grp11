#!/usr/bin/env bash
set -euo pipefail

PROJECT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
OUTPUT_DIR="$PROJECT_DIR/exe_files"
BUILD_DIR="$OUTPUT_DIR/build"
DIST_DIR="$OUTPUT_DIR/dist"
PACKAGE_NAME="APM-linux-x86_64"
PACKAGE_DIR="$OUTPUT_DIR/$PACKAGE_NAME"
PYTHON="$PROJECT_DIR/.venv/bin/python"

if [[ ! -x "$PYTHON" ]]; then
  printf 'Project virtualenv not found. Create it and install requirements first.\n' >&2
  exit 1
fi

"$PYTHON" -m pip install pyinstaller
mkdir -p "$BUILD_DIR" "$DIST_DIR" "$PACKAGE_DIR"

"$PYTHON" -m PyInstaller \
  --noconfirm \
  --clean \
  --onefile \
  --name APM \
  --distpath "$DIST_DIR" \
  --workpath "$BUILD_DIR/work" \
  --specpath "$BUILD_DIR" \
  --add-data "$PROJECT_DIR/templates:templates" \
  --add-data "$PROJECT_DIR/static:static" \
  "$PROJECT_DIR/app.py"

cp "$DIST_DIR/APM" "$PACKAGE_DIR/APM"
cp "$PROJECT_DIR/static/assets/apm-icon.svg" "$PACKAGE_DIR/apm-icon.svg"
cp "$OUTPUT_DIR/install_launcher.sh" "$PACKAGE_DIR/install_launcher.sh"
cp "$OUTPUT_DIR/README-linux-x86_64.txt" "$PACKAGE_DIR/README.txt"
(cd "$OUTPUT_DIR" && zip -qr -FS "$PACKAGE_NAME.zip" "$PACKAGE_NAME")
printf 'Created %s\n' "$OUTPUT_DIR/$PACKAGE_NAME.zip"