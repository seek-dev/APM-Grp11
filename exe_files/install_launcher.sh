#!/usr/bin/env bash
set -euo pipefail

PACKAGE_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
INSTALL_DIR="${XDG_DATA_HOME:-$HOME/.local/share}/apm-printer"
ICON_DIR="${XDG_DATA_HOME:-$HOME/.local/share}/icons/hicolor/scalable/apps"
APPLICATIONS_DIR="${XDG_DATA_HOME:-$HOME/.local/share}/applications"

mkdir -p "$INSTALL_DIR" "$ICON_DIR" "$APPLICATIONS_DIR"
install -m 755 "$PACKAGE_DIR/APM" "$INSTALL_DIR/APM"
install -m 644 "$PACKAGE_DIR/apm-icon.svg" "$ICON_DIR/apm-printer.svg"

printf '[Desktop Entry]\nType=Application\nName=APM Printer\nComment=Start APM and open the connection display\nExec="%s"\nIcon=apm-printer\nTerminal=true\nCategories=Utility;\nStartupNotify=true\n' \
  "$INSTALL_DIR/APM" > "$APPLICATIONS_DIR/apm-printer.desktop"
chmod 644 "$APPLICATIONS_DIR/apm-printer.desktop"

printf 'Installed APM Printer in the Applications menu.\n'