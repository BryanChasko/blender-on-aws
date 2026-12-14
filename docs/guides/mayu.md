# guide: mayu waving in the garden

<img src="../assets/mayu-garden.webp" width="320" alt="mayu from the fuzzypixel short picchu waving on a garden path">

| what      | value                                                                                                    |
| --------- | -------------------------------------------------------------------------------------------------------- |
| character | mayu from picchu by fuzzypixel, an amazon creative team                                                  |
| source    | [aws-samples/nimblestudio-demo-assets](https://github.com/aws-samples/nimblestudio-demo-assets), `picchu/assets/char/mayu` |
| license   | cc-by-nc-4.0: non-commercial use, with credit                                                            |
| hdri      | `textures/render/ninomaru_teien_4k.exr` from the same folder                                             |
| scripts   | [`pose_loop.py`](../../examples/pose-loop/pose_loop.py), [`composite.py`](../../examples/pose-loop/composite.py) |
| specs     | [`mayu-plate.json`](../../examples/pose-loop/specs/mayu-plate.json), [`mayu-wave.json`](../../examples/pose-loop/specs/mayu-wave.json) |
| render    | cycles on the a10g: one background plate at 128 samples, then 48 foreground frames at 64 samples, 480x600 |
| time      | 661 s for the 48 foreground frames, plus the composite, on `g5.2xlarge`. peak ram 11 gb for the whole job         |

## how the loop works

- **mayu's feet are on the path.** the file's world lights the scene but shows black to the camera. an hdri
  shown as a plain background floats the character in front of a photo. the plate pass projects the hdri onto a
  floor disc. set `capture_height` to 1.4 m, the photo's capture height. set `rotation_deg` to -60 to face the
  path, so the ground in the image is geometry mayu stands on. the foreground pass renders mayu on a transparent
  film with a shadow catcher. `composite.py` lays each frame over the plate on the instance.
- **mayu's arms show.** the poncho covers both arms when they hang at the sides, so a lowered-arms pose reads as no
  arms at all. the right arm raises (`FK-UpperArm.R` z 75, `FK-Forearm.R` z 58) then waves from the forearm to the wrist.
- **fk, not ik.** the rig's `Properties` bone holds `ik_left_upperarm`, `ik_right_upperarm`. both go to 0 before
  the fk bones are keyed.

## recreate the loop

```bash
mkdir -p job && cp examples/open-blend/fetch.sh examples/pose-loop/{pose_loop.py,composite.py} \
  examples/pose-loop/specs/mayu-*.json bin/pack-webp job/
bin/blender-ec2 put mayu job
bin/blender-ec2 run mayu '
  dnf install -y -q python3-pillow &&
  bash in/fetch.sh nimble picchu/assets/char/mayu a &&
  M=a/nimble/picchu/assets/char/mayu/rig/mayu_rig_render.blend &&
  $BLENDER --enable-autoexec $M -P in/pose_loop.py -- --spec in/mayu-plate.json --out out/plate --still 1 --size 480x600 --samples 128 &&
  $BLENDER --enable-autoexec $M -P in/pose_loop.py -- --spec in/mayu-wave.json --out out/mayu --frames 48 --size 480x600 --samples 64 &&
  python3 in/composite.py out/plate/f_0001.png out/mayu &&
  bash in/pack-webp out/mayu out/mayu-garden.webp 66 78' 3600
bin/blender-ec2 get mayu ./out
```

## change the loop

- use a `g5.2xlarge`. at full resolution the render rig peaks at 21.9 gb. a 16 gb `g5.xlarge` kills the render.
- the plate renders once. any number of foreground loops can reuse the plate while the camera stays put.
- the composite is flat rgb: no transparency in this one, because the garden is the point.
