#!/usr/bin/env bash
# Runs each server twice (without and with the 50k vectors) and records memory, latency and throughput with ab.
cd "$(dirname "$0")"; API=../../papierkram-api
OUT=results.txt; : > $OUT
rss() { local pid=$(lsof -tiTCP:$1 -sTCP:LISTEN | head -1); echo "$(( $(ps -o rss= -p $pid) / 1024 ))MB/fp:$(footprint -p $pid 2>/dev/null | awk -F'Footprint: ' '/Footprint:/{print $2; exit}' | awk '{print $1}')MB"; }
abrun() { ab -q -k -n $1 -c $2 "http://127.0.0.1:$3$4" 2>/dev/null | awk '/Requests per second/{rps=$4} /^  50%/{p50=$2} /^  95%/{p95=$2} END{printf "rps=%s p50=%sms p95=%sms", rps, p50, p95}'; }
run() { # name port cmd...
  local name=$1 port=$2; shift 2
  for mode in --novec ""; do
    ( "$@" $mode > /tmp/langbench-$name.log 2>&1 & )
    for i in $(seq 1 100); do curl -s -m 1 127.0.0.1:$port/health >/dev/null && break; sleep 0.2; done
    for i in $(seq 1 30); do curl -s "127.0.0.1:$port/search?q=menu" >/dev/null; done
    if [ "$mode" = "--novec" ]; then
      echo "$name | no vectors | idle mem $(rss $port) | /health c8: $(abrun 20000 8 $port /health)" | tee -a $OUT
    else
      m0=$(rss $port)
      lat=$(abrun 300 1 $port "/search?q=menu")
      thr=$(abrun 2000 8 $port "/search?q=menu")
      echo "$name | 50k vectors | mem loaded $m0 | search c1: $lat | search c8: $thr | mem after $(rss $port)" | tee -a $OUT
    fi
    kill $(lsof -tiTCP:$port -sTCP:LISTEN) 2>/dev/null; sleep 1
  done
}
run go     9101 ./go_server 9101
run node   9102 node --no-warnings js_server.mjs 9102
run bun    9103 bun js_server.mjs 9103
run python 9104 "$API/.venv/bin/python" py_server.py 9104
