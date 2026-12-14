# guide: rain waving

<img src="../assets/rain-wave.webp" width="320" alt="the blender studio character rain waving, transparent background">

| what      | value                                                                                                  |
| --------- | ------------------------------------------------------------------------------------------------------ |
| character | rain, [studio.blender.org/characters/rain](https://studio.blender.org/characters/rain/v4/), marked free |
| credit    | rain rig (cc) blender foundation \| studio.blender.org                                                 |
| rig       | cloudrig, made for blender 5.2 lts. ships ik arms, fk arms, a properties bone holding the ik/fk switches |
| script    | [`examples/pose-loop/pose_loop.py`](../../examples/pose-loop/pose_loop.py)                             |
| spec      | [`examples/pose-loop/specs/rain-wave.json`](../../examples/pose-loop/specs/rain-wave.json)             |
| render    | cycles on the a10g, 64 samples, 480x600, transparent film, shadow catcher, three area lights, 24 frames, 3.2 s loop |
| time      | 259 s on `g5.2xlarge` for 48 frames, fetch excluded. the 24 frame render is untested                  |
| file      | 256 kb, lossy quality 80, alpha quality 60                                                             |

## how the loop works

the file opens with the rig in the rest pose, arms straight out. two steps turn that into a pose:

- **pose through the rig's own controls.** cloudrig arms start in ik, so rotating the fk bones does nothing until
  the switch moves. the spec sets `Properties_IKFK` `ik_arm_left`, `ik_arm_right` to 0, then keys
  `FK-Upperarm`, `FK-Forearm`, `FK-Hand`. cloudrig is built to be animated through those controls. do not key the deform
  bones.
- **move the character, not the camera.** the camera is fixed. the forearm swings with the hand on a sine that ends where
  the swing starts (`sin(2 pi (cycles t / frames + phase))`). the loop has no seam. the head, chest sway a few
  degrees, so rain does not look frozen.

## recreate the loop

```bash
mkdir -p job && cp examples/open-blend/fetch.sh examples/pose-loop/pose_loop.py examples/pose-loop/specs/rain-wave.json bin/pack-webp job/
bin/blender-ec2 put rain job
bin/blender-ec2 run rain '
  bash in/fetch.sh studio https://studio.blender.org/characters/rain/v4/ a &&
  $BLENDER --enable-autoexec a/character.blend -P in/pose_loop.py -- --spec in/rain-wave.json \
    --out out/rain --frames 24 --size 480x600 --samples 64 &&
  bash in/pack-webp out/rain out/rain-wave.webp 133 80'
bin/blender-ec2 get rain ./out
```

the published file comes from the 48 frame render of the earlier version. `bin/shrink-webp` keeps every second frame, holds the loop at 3.2 s, lowers the alpha quality (`img2webp` has no alpha quality option):

```bash
bin/shrink-webp docs/assets/rain-wave.webp docs/assets/rain-wave.webp 2 3200 80 60
```

verified 2026-12-14 by `bin/shrink-webp` (24 frames, 3200 ms, 256020 bytes, exit 0). the ec2 recreate steps with 24 frames are untested.

alpha quality 30 shows blocky edges on the shadow catcher. 60 looks like the original.

## change the loop

- find the axis first. render four stills with one bone turned 60 degrees on x, then on z. compare them
  (`--still 1`). rain's arms raise on z. each rig is different. left/right sides are often mirrored.
- check the sampled phases. a two-cycle swing sampled at frames 1, 13, 25, 37 of 48 lands on zero every
  time. that sampling looks frozen in a contact sheet. sample at the quarter points of one cycle.
- other free characters on the same page (snow, ellie, einar, the sprite fright cast) use cloudrig too. property names, spec shape: both stay the same.
