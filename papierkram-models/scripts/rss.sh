#!/bin/zsh
# rss.sh <port>: resident memory of the llama-server on that port, in GB (phys_footprint via ps rss)
pid=$(pgrep -f "llama-server.*--port $1" | head -1); ps -o rss= -p $pid | awk '{printf "%.2f GB\n",$1/1048576}'
