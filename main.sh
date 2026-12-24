#!/bin/sh
set -e

python3 src/main.py
cd docs
exec python3 -m http.server 8888 --bind 127.0.0.1
