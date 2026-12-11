#!/usr/bin/env bash
# Same search test without HTTP keep-alive (ab -k hangs on Bun), all four servers, 50k vectors loaded.
cd "$(dirname "$0")"
fp()  { footprint -p "$1" 2>/dev/null | awk -F'Footprint: ' '/Footprint:/{print $2; exit}' | awk '{print $1"MB"}'; }
abrun() { ab -q -n "$1" -c "$2" "http://127.0.0.1:$3$4" 2>/dev/null | awk '/Requests per second/{rps=$4} /^  50%/{p50=$2} /^  95%/{p95=$2} END{printf "rps=%s p50=%sms p95=%sms", rps, p50, p95}'; }
one() { local name=$1 port=$2; shift 2
  "$@" > /dev/null 2>&1 & local pid=$!
  for i in $(seq 1 100); do curl -s -m 1 "127.0.0.1:$port/health" >/dev/null && break; sleep 0.2; done
  for i in $(seq 1 30); do curl -s "127.0.0.1:$port/search?q=menu" >/dev/null; done
  echo "$name no-keepalive | rss $(( $(ps -o rss= -p $pid)/1024 ))MB fp $(fp $pid) | search c1: $(abrun 300 1 $port '/search?q=menu') | c8: $(abrun 1000 8 $port '/search?q=menu')" | tee -a results.txt
  kill $pid; wait $pid 2>/dev/null; sleep 1; }
one go     9101 ./go_server 9101
one node   9102 node --no-warnings js_server.mjs 9102
one bun    9103 bun js_server.mjs 9103
one python 9104 ../../papierkram-api/.venv/bin/python py_server.py 9104
