#!/bin/bash
# end to end on the gpu instance: sumerian host rig -> asl sign clip -> rendered frames.
#   run.sh <sign> <host>          run.sh thank-you fiona
# 1. fetch the host rig from aws-samples/amazon-sumerian-hosts and convert the host .gltf to the .glb the asl scripts read
# 2. clone BryanChasko/blender-asl-cheremes-public and export the sign as a 72-frame glb clip
# 3. play that clip on the same host and render the clip with ../sumerian-host/render_host.py
# 4. pack the frames into one animated webp on the instance (bin/pack-webp), so only the webp and the clip travel
# expects $BLENDER from bin/blender-ec2 and the job's in/ folder holding this file, the sumerian-host files
# and bin/pack-webp.
set -euo pipefail
[ "$#" -eq 2 ] || { sed -n '2,7p' "$0"; exit 2; }
SIGN="$1" HOST="$2"
case "$HOST" in fiona | cristine | grace | maya) BUCKET=adult_female ;; *) BUCKET=adult_male ;; esac

bash in/fetch.sh "$BUCKET" "$HOST" stand_idle assets >/dev/null
mkdir -p rigs/"$HOST"
$BLENDER --python-expr "import bpy,sys; bpy.ops.wm.read_factory_settings(use_empty=True); bpy.ops.import_scene.gltf(filepath='assets/${HOST}/${HOST}.gltf'); bpy.ops.export_scene.gltf(filepath='rigs/${HOST}/${HOST}.glb', export_format='GLB')" >/dev/null

git clone -q --depth 1 https://github.com/BryanChasko/blender-asl-cheremes-public.git asl
export RIG_DIR="$PWD/rigs"
$BLENDER -P asl/scripts/blender/export_sign_clip.py -- --sign "$SIGN" --rig "$HOST" --out "out/sign-${SIGN}-${HOST}.glb" | tail -2

$BLENDER -P in/render_host.py -- --rig "assets/${HOST}/${HOST}.gltf" --anim "out/sign-${SIGN}-${HOST}.glb" \
  --out out/frames --frames 72 --step 2 | grep HOST_RENDER
bash in/pack-webp out/frames "out/sign-${SIGN}-${HOST}.webp" 83 80
