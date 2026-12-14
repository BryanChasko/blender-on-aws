#!/bin/bash
# fetch a production .blend onto the instance.
#   fetch.sh studio <character-page-url> <dest>       a free character from studio.blender.org/characters
#   fetch.sh nimble <repo-subdir> <dest>              a folder of aws-samples/nimblestudio-demo-assets
#   fetch.sh studio https://studio.blender.org/characters/rain/v4/ assets
#   fetch.sh nimble picchu/assets/char/mayu assets
# studio characters are cc-by: credit "<name> rig (cc) blender foundation | studio.blender.org".
# the nimble studio assets are cc-by-nc-4.0: non-commercial use only.
set -euo pipefail
[ "$#" -eq 3 ] || { sed -n '2,8p' "$0"; exit 2; }
KIND="$1" SRC="$2" DEST="$3"
mkdir -p "$DEST"
case "$KIND" in
  studio)
    link=$(curl -fsSL "$SRC" | grep -oE 'href="/download-source/files/[^"]+\.blend"' | head -1 | cut -d'"' -f2)
    [ -n "$link" ] || { echo "no .blend download link on $SRC" >&2; exit 1; }
    curl -fsSL -o "$DEST/character.blend" "https://studio.blender.org${link}"
    ;;
  nimble)
    git clone -q --depth 1 --filter=blob:none --sparse https://github.com/aws-samples/nimblestudio-demo-assets.git "$DEST/nimble"
    git -C "$DEST/nimble" sparse-checkout set "$SRC"
    ;;
  *) echo "kind is studio or nimble" >&2; exit 2 ;;
esac
find "$DEST" -name '*.blend' -printf '%s %p\n' | head -20
