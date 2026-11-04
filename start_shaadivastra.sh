#!/usr/bin/env bash
set -e
cd "$(dirname "$0")"
echo "Starting ShaadiVastra Atelier Platform on http://localhost:8090 ..."
python3 api_server.py
