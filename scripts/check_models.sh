#!/bin/zsh
# Check the four model servers answer on 127.0.0.1.
for p in 8080 8081 8090 8091; do
  if curl -s -m 3 http://127.0.0.1:$p/health | grep -q '"ok\|ok"\|"status":"ok"\|"ok": true'; then echo "$p ok"; else echo "$p DOWN"; fi; done
