#!/bin/zsh
# Speech-to-text server (models loaded once, kept in memory). Port 8091. STT_ENGINE=moonshine (default) | parakeet
H="${0:A:h}"
exec "$H/../models/.venv/bin/python" -I "$H/stt_server.py"
