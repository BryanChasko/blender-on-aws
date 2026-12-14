#!/bin/bash
# fetch one sumerian host rig, plus one animation clip, from aws-samples/amazon-sumerian-hosts (mainline2.0).
#   fetch.sh <bucket adult_female|adult_male> <host> <clip> <dest>
#   fetch.sh adult_female fiona stand_idle assets
# the gltf references the .bin file, plus the textures, by relative path, so those files are fetched next to the gltf.
set -euo pipefail
[ "$#" -eq 4 ] || { sed -n '2,5p' "$0"; exit 2; }
BUCKET="$1" HOST="$2" CLIP="$3" DEST="$4"
BASE="https://raw.githubusercontent.com/aws-samples/amazon-sumerian-hosts/mainline2.0/packages/demos-babylon/src/character-assets"
API="https://api.github.com/repos/aws-samples/amazon-sumerian-hosts/git/trees/mainline2.0?recursive=1"
mkdir -p "$DEST"
PREFIX="packages/demos-babylon/src/character-assets/characters/${BUCKET}/${HOST}/"
curl -fsSL "$API" | python3 -c '
import json, sys
prefix = sys.argv[1]
for t in json.load(sys.stdin)["tree"]:
    if t["type"] == "blob" and t["path"].startswith(prefix):
        print(t["path"][len(prefix):])
' "$PREFIX" | while read -r rel; do
  mkdir -p "$DEST/${HOST}/$(dirname "$rel")"
  curl -fsSL -o "$DEST/${HOST}/${rel}" "${BASE}/characters/${BUCKET}/${HOST}/${rel}"
done
curl -fsSL -o "$DEST/${CLIP}.glb" "${BASE}/animations/${BUCKET}/${CLIP}.glb"
find "$DEST" -maxdepth 2 -type f | head -20
