#!/bin/bash
set -e
set -x

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"

for deb in "$SCRIPT_DIR"/*.deb; do
    if [[ -f "$deb" ]]; then
        dpkg -i "$deb"
    fi
done

