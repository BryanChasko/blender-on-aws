# assets to practice on

three free sources of rigged characters, all tested headless on the gpu box on 2026-12-13. each runs with one
command from `examples/`.

<table>
  <tr>
    <td width="33%"><img src="assets/thank-you-fiona.webp" width="100%" alt="the amazon sumerian host fiona signing thank-you, rendered headless on ec2"></td>
    <td width="33%"><img src="assets/rain-turntable.webp" width="100%" alt="turntable of the blender studio character rain"></td>
    <td width="33%"><img src="assets/mayu-turntable.webp" width="100%" alt="turntable of mayu from the fuzzypixel short picchu"></td>
  </tr>
  <tr>
    <td>fiona from amazon sumerian hosts, playing the asl sign thank-you exported by blender-asl-cheremes-public. the clip plays raw on the bind pose, so the off hand stays in the rig's rest pose; in the engine it is added on top of the idle. 36 rendered frames packed into a 30-frame webp (img2webp merges identical frames), 27 s for the whole job</td>
    <td>rain rig (cc) blender foundation | studio.blender.org. eevee turntable, 24 frames in 23 s</td>
    <td>mayu from picchu by fuzzypixel, an amazon creative team (cc-by-nc-4.0). eevee turntable with the file's own world, 21.9 gb peak ram</td>
  </tr>
</table>

## amazon sumerian hosts

[aws-samples/amazon-sumerian-hosts](https://github.com/aws-samples/amazon-sumerian-hosts), branch `mainline2.0`.
gltf characters and glb animation clips built for babylon.js and three.js, under
`packages/demos-babylon/src/character-assets/`.

- characters: `adult_female` (cristine, fiona, grace, maya) and `adult_male` (jay, luke, preston, wes)
- clips per bucket: `stand_idle`, `gesture`, `emote`, `poi`, `lipsync`, `blink`, `face_idle`. every host in a
  bucket shares one skeleton, so any clip in the bucket plays on any host in it
- license: code mit-0, assets cc-by-4.0
- files are plain git blobs, not lfs: fetch them from `raw.githubusercontent.com`

```bash
bin/blender-box put host examples/sumerian-host
bin/blender-box run host 'bash in/fetch.sh adult_female fiona stand_idle assets && $BLENDER -P in/render_host.py -- --rig assets/fiona/fiona.gltf --anim assets/stand_idle.glb --out out/frames'
```

24 frames of fiona in her idle, fetch included: 34 s round trip from the laptop.

## asl signs on those hosts

[BryanChasko/blender-asl-cheremes-public](https://github.com/BryanChasko/blender-asl-cheremes-public) authors asl
signs from cheremes (handshape, location, movement, palm orientation) and exports each one as a 72-frame glb clip
on the sumerian skeleton. [`examples/asl-sign/run.sh`](../examples/asl-sign/run.sh) does the whole chain on the box:
fetch the rig, convert the gltf to glb, clone the public repo, export the sign, play it on the host, pack the frames
into one webp.

```bash
mkdir -p job && cp examples/sumerian-host/* examples/asl-sign/run.sh bin/pack-webp job/
bin/blender-box put asl job
bin/blender-box run asl 'bash in/run.sh thank-you fiona'
```

## blender studio character library

[studio.blender.org/characters](https://studio.blender.org/characters/): fully rigged characters from the blender
open movies. rain, snow, ellie, einar, the sprite fright cast and the spring cast are marked free. credit each one
the way its page says, for rain: "rain rig (cc) blender foundation | studio.blender.org".

- the page links the `.blend` under `/download-source/files/...`. a plain `curl -L` downloaded rain with no login
- character files ship rigs, not shots: often no camera and no light.
  [`examples/open-blend/render_blend.py`](../examples/open-blend/render_blend.py) frames the visible meshes,
  orbits a camera and adds a light rig only when the file has none
- rig ui scripts build their drivers at load: pass `--enable-autoexec`

```bash
bin/blender-box put rain examples/open-blend
bin/blender-box run rain 'bash in/fetch.sh studio https://studio.blender.org/characters/rain/v4/ assets && $BLENDER --enable-autoexec assets/character.blend -P in/render_blend.py -- --out out/turn'
```

## nimble studio demo assets

[aws-samples/nimblestudio-demo-assets](https://github.com/aws-samples/nimblestudio-demo-assets): production rigs from
fuzzypixel's shorts. picchu (blender 3.2, mayu), getting fuzzy and shockingly fuzzy (blender 2.92+), spanner (maya).
license cc-by-nc-4.0: non-commercial only.

- the repo is 1.26 gb. a sparse clone of one character keeps the fetch small: mayu is 615 mb with textures
- `mayu_rig_render.blend` subdivides at render time and peaked at 21.9 gb of ram. it was killed on a 16 gb
  `g5.xlarge` and rendered in 111 s (fetch included) on a 32 gb `g5.2xlarge`
- the 3.2-era rig opens in 5.2 with 14 dependency-cycle warnings from its drivers. it still renders

```bash
bin/blender-box put mayu examples/open-blend
bin/blender-box run mayu 'bash in/fetch.sh nimble picchu/assets/char/mayu assets && $BLENDER --enable-autoexec assets/nimble/picchu/assets/char/mayu/rig/mayu_rig_render.blend -P in/render_blend.py -- --out out/turn'
```
