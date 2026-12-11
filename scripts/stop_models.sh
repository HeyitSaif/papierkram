#!/bin/zsh
# Stop whatever listens on the four model ports.
for p in 8080 8081 8090 8091; do pid=$(lsof -tiTCP:$p -sTCP:LISTEN); [[ -n $pid ]] && kill $pid && echo "stopped $p"; done; true
