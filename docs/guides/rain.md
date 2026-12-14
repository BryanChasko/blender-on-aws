# guide: rain waving

<img src="../assets/rain-wave.webp" width="320" alt="the blender studio character rain waving, transparent background">

| what      | value                                                                                                  |
| --------- | ------------------------------------------------------------------------------------------------------ |
| character | rain, [studio.blender.org/characters/rain](https://studio.blender.org/characters/rain/v4/), marked free |
| credit    | rain rig (cc) blender foundation \| studio.blender.org                                                 |
| rig       | cloudrig, made for blender 5.2 lts. ships ik and fk arms and a properties bone with the ik/fk switches |
| script    | [`examples/pose-loop/pose_loop.py`](../../examples/pose-loop/pose_loop.py)                             |
| spec      | [`examples/pose-loop/specs/rain-wave.json`](../../examples/pose-loop/specs/rain-wave.json)             |
| render    | cycles on the a10g, 64 samples, 480x600, transparent film, shadow catcher, three area lights, 48 frames |
| time      | 259 s on `g5.2xlarge`, fetch excluded                                                                  |

## why it looks right now

the first version was a turntable of the file as it opens: the rig in its rest pose, arms straight out, the camera
circling. two fixes:

- **pose through the rig's own controls.** cloudrig arms start in ik, so rotating the fk bones does nothing until
  the switch moves. the spec sets `Properties_IKFK` `ik_arm_left` and `ik_arm_right` to 0, then keys
  `FK-Upperarm`, `FK-Forearm` and `FK-Hand`. cloudrig is built to be animated through those controls, never the deform
  bones.
- **move the character, not the camera.** the camera is fixed. the forearm and hand swing on a sine that ends where
  it starts (`sin(2 pi (cycles t / frames + phase))`), so the loop has no seam, and the head and chest sway a few
  degrees so she does not look frozen.

## recreate it

```bash
mkdir -p job && cp examples/open-blend/fetch.sh examples/pose-loop/pose_loop.py examples/pose-loop/specs/rain-wave.json bin/pack-webp job/
bin/blender-box put rain job
bin/blender-box run rain '
  bash in/fetch.sh studio https://studio.blender.org/characters/rain/v4/ a &&
  $BLENDER --enable-autoexec a/character.blend -P in/pose_loop.py -- --spec in/rain-wave.json \
    --out out/rain --frames 48 --size 480x600 --samples 64 &&
  bash in/pack-webp out/rain out/rain-wave.webp 66 80'
bin/blender-box get rain ./out
```

## change it

- find the axis first. render four stills with one bone turned 60 degrees on x, then z, and compare them
  (`--still 1`). rain's arms raise on z. each rig is different, and left and right are often mirrored.
- check the phases you sample. a two-cycle swing sampled at frames 1, 13, 25 and 37 of 48 lands on zero every
  time and looks frozen in a contact sheet. sample at the quarter points of one cycle.
- other free characters on the same page (snow, ellie, einar, the sprite fright cast) use cloudrig too, so the
  same property names and the same spec shape apply.
