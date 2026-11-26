#!/usr/bin/env bash
# DIVA YouTube AI Assistant Backend Start Script
set -e
DIR="$( cd "$( dirname "${BASH_SOURCE[0]}" )" >/dev/null 2>&1 && pwd )"
cd "$DIR"
python3 run_backend.py
