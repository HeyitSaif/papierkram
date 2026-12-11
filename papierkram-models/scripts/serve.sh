#!/bin/zsh
# serve.sh <port> <llama-server args...> : start, wait for health, print pid
port=$1; shift
pkill -f "llama-server.*--port $port" 2>/dev/null; sleep 1
nohup llama-server "$@" --host 127.0.0.1 --port $port > ~/Models/hackathon/akte-models/logs/$port.log 2>&1 &
pid=$!
for i in {1..120}; do curl -sf http://127.0.0.1:$port/health >/dev/null && { echo "up pid=$pid"; exit 0; }; sleep 1; done
echo "FAILED"; tail -20 ~/Models/hackathon/akte-models/logs/$port.log; exit 1
