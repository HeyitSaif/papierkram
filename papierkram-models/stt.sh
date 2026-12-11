#!/bin/zsh
# Usage: ./stt.sh file.wav [tiny|medium|de]   (16 kHz mono WAV)   Live mic: .venv/bin/moonshine-voice mic --language en
H="${0:A:h}/../models"; M="$H/moonshine/download.moonshine.ai/model"
case "${2:-tiny}" in
  tiny) P=($M/tiny-streaming-en/*/); A=2;; medium) P=($M/medium-streaming-en/*/); A=5;; de) P=($M/small-streaming-de/*/); A=4;;
esac
exec "$H/.venv/bin/moonshine-voice" transcribe --model-path "$P[1]" --model-arch $A --wav-path "$1" --quiet
