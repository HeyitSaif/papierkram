#!/bin/zsh
# Stop the web app, the API and the four model servers.
for p in 3000 8765; do pid=$(lsof -tiTCP:$p -sTCP:LISTEN); [[ -n $pid ]] && kill $pid && echo "stopped $p"; done
"${0:A:h}/stop_models.sh"
