#!/bin/zsh
# Empty data/brain/: removes every filed file, digest and the index, keeps README.md, .brainignore, an empty
# INDEX.md and the empty category folders. Stop the API first (it holds the SQLite file open).
set -e
ROOT=${0:A:h:h}
BRAIN="$ROOT/data/brain"
curl -s -m 1 http://127.0.0.1:8765/health > /dev/null 2>&1 && { echo "The API on :8765 is running; stop it first."; exit 1; }
echo "This deletes everything filed in $BRAIN (README.md, .brainignore and the folder skeleton stay)."
printf 'Type yes to continue: '
read -r answer
[[ "$answer" == "yes" ]] || { echo "Aborted."; exit 1; }
rm -rf "$BRAIN/.index"
for d in "$BRAIN"/*(/N); do find "$d" -mindepth 1 -delete; done
printf '# Index\n\n| Date | Category | Title | File | Digest | Status |\n|---|---|---|---|---|---|\n' > "$BRAIN/INDEX.md"
echo "Brain reset."
