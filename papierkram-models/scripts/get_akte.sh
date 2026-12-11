#!/bin/zsh
set -e
dl(){ mkdir -p "$3"; curl -sSL -C - -o "$3/$(basename $2)" "https://huggingface.co/$1/resolve/main/$2"; echo "got $2"; }
M=~/Models/hackathon/akte-models
dl unsloth/Qwen3.5-4B-MTP-GGUF Qwen3.5-4B-UD-Q4_K_XL.gguf $M/qwen35-4b-mtp
dl unsloth/Qwen3.5-2B-MTP-GGUF Qwen3.5-2B-UD-Q4_K_XL.gguf $M/qwen35-2b-mtp
dl unsloth/Qwen3.5-2B-GGUF mmproj-F16.gguf $M/qwen35-2b-mmproj
dl unsloth/Qwen3.5-4B-MTP-GGUF Qwen3.5-4B-Q8_0.gguf $M/qwen35-4b-mtp
echo ALLDONE
