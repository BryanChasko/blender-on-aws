# assets to practice on

three free sources of rigged characters, all tested headless on the gpu instance on 2026-12-13. each runs with one
command from `examples/`.

<table>
  <tr>
    <td width="33%"><img src="assets/fiona-wave.webp" width="100%" alt="the amazon sumerian host fiona waving, transparent background"></td>
    <td width="33%"><img src="assets/rain-wave.webp" width="100%" alt="the blender studio character rain waving, transparent background"></td>
    <td width="33%"><img src="assets/mayu-garden.webp" width="100%" alt="mayu from the fuzzypixel short picchu waving on a garden path"></td>
  </tr>
  <tr>
    <td valign="top">fiona from amazon sumerian hosts, the <code>wave</code> gesture added over <code>stand_idle</code>. <a href="guides/fiona.md">guide</a></td>
    <td valign="top">rain rig (cc) blender foundation | studio.blender.org, posed through the fk controls. <a href="guides/rain.md">guide</a></td>
    <td valign="top">mayu from picchu by fuzzypixel, an amazon creative team (cc-by-nc-4.0), on the garden hdri projected as ground. <a href="guides/mayu.md">guide</a></td>
  </tr>
</table>

## amazon sumerian hosts

[aws-samples/amazon-sumerian-hosts](https://github.com/aws-samples/amazon-sumerian-hosts), branch `mainline2.0`.
gltf characters, glb animation clips built for babylon.js, three.js, under
`packages/demos-babylon/src/character-assets/`.

- characters: `adult_female` (cristine, fiona, grace, maya), `adult_male` (jay, luke, preston, wes)
- clips per bucket: `stand_idle`, `gesture`, `emote`, `poi`, `lipsync`, `blink`, `face_idle`. every host in a
  bucket shares one skeleton, so any clip in the bucket plays on any host in the bucket
- license: code mit-0, assets cc-by-4.0
- files are plain git blobs, not lfs: fetch them from `raw.githubusercontent.com`

```bash
bin/blender-ec2 put host examples/sumerian-host
bin/blender-ec2 run host 'bash in/fetch.sh adult_female fiona stand_idle assets && $BLENDER -P in/render_host.py -- --rig assets/fiona/fiona.gltf --anim assets/stand_idle.glb --out out/frames'
```

24 frames of fiona idling, fetch included: 34 s round trip from the laptop.

## asl signs on those hosts

[BryanChasko/blender-asl-cheremes-public](https://github.com/BryanChasko/blender-asl-cheremes-public) authors asl
signs from cheremes (handshape, location, movement, palm orientation). each sign exports as a 72-frame glb clip
on the sumerian skeleton. [`examples/asl-sign/run.sh`](../examples/asl-sign/run.sh) runs the whole chain on the instance. the script fetches the rig, converts the gltf to glb, clones the public repo, exports the sign, plays the sign on the host, packs the frames
into one webp.

```bash
mkdir -p job && cp examples/sumerian-host/* examples/asl-sign/run.sh bin/pack-webp job/
bin/blender-ec2 put asl job
bin/blender-ec2 run asl 'bash in/run.sh thank-you fiona'
```

## blender studio character library

[studio.blender.org/characters](https://studio.blender.org/characters/): fully rigged characters from the blender
open movies. rain, snow, ellie, einar, the sprite fright cast, the spring cast are marked free. credit each one
the way the asset page asks, for rain: "rain rig (cc) blender foundation | studio.blender.org".

- the page links the `.blend` under `/download-source/files/...`. a plain `curl -L` downloaded rain with no login
- character files ship rigs, not shots: often no camera, no light.
  [`examples/open-blend/render_blend.py`](../examples/open-blend/render_blend.py) frames the visible meshes,
  orbits a camera, then adds a light rig only when the file has none
- rig ui scripts build their drivers at load: pass `--enable-autoexec`

```bash
bin/blender-ec2 put rain examples/open-blend
bin/blender-ec2 run rain 'bash in/fetch.sh studio https://studio.blender.org/characters/rain/v4/ assets && $BLENDER --enable-autoexec assets/character.blend -P in/render_blend.py -- --out out/turn'
```

## nimble studio demo assets

[aws-samples/nimblestudio-demo-assets](https://github.com/aws-samples/nimblestudio-demo-assets): production rigs from
fuzzypixel's shorts. picchu (blender 3.2, mayu), getting fuzzy, shockingly fuzzy (blender 2.92+), spanner (maya).
license cc-by-nc-4.0: non-commercial only.

- the repo is 1.26 gb. a sparse clone of one character keeps the fetch small: mayu is 615 mb with textures
- `mayu_rig_render.blend` subdivides at render time. the file peaks at 21.9 gb of ram. a 16 gb `g5.xlarge` kills
  the render; a 32 gb `g5.2xlarge` renders the file in 111 s, fetch included
- the 3.2-era rig opens in 5.2 with 14 dependency-cycle warnings from the rig drivers. the file still renders

```bash
bin/blender-ec2 put mayu examples/open-blend
bin/blender-ec2 run mayu 'bash in/fetch.sh nimble picchu/assets/char/mayu assets && $BLENDER --enable-autoexec assets/nimble/picchu/assets/char/mayu/rig/mayu_rig_render.blend -P in/render_blend.py -- --out out/turn'
```
