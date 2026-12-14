# guide: fiona waving

<img src="../assets/fiona-wave.webp" width="320" alt="the amazon sumerian host fiona waving, transparent background">

| what      | value                                                                                                   |
| --------- | ------------------------------------------------------------------------------------------------------- |
| character | fiona, `adult_female` bucket of [amazon sumerian hosts](https://github.com/aws-samples/amazon-sumerian-hosts) (branch `mainline2.0`) |
| license   | assets cc-by-4.0, code mit-0                                                                            |
| clips     | `stand_idle.glb` and the `wave` action inside `gesture.glb`                                             |
| script    | [`examples/sumerian-host/render_gesture.py`](../../examples/sumerian-host/render_gesture.py)            |
| render    | cycles on the a10g, 64 samples, 400x500, transparent film, shadow catcher, 51 frames at step 3 (100 ms each)|
| time      | 144 s on `g5.2xlarge`, fetch included                                                                   |

## why it looks right now

the first version played the asl thank-you clip raw on the bind pose. every bone the clip did not key sat in the
rest pose, so the off arm hung stiff and the signing hand read as a grab at the throat. the hosts engine never
plays a gesture that way: it puts the gesture on an additive layer over the idle. `render_gesture.py` bakes the
same thing into one action, per bone and per frame:

```
rotation = idle(frame) @ (gesture(first frame)^-1 @ gesture(frame))
```

so the body keeps breathing and shifting weight from `stand_idle`, and only the waving arm moves on top of it.

## recreate it

```bash
mkdir -p job && cp examples/sumerian-host/{fetch.sh,render_gesture.py} bin/pack-webp job/
bin/blender-box put fiona job
bin/blender-box run fiona '
  bash in/fetch.sh adult_female fiona stand_idle h &&
  curl -fsSL -o h/gesture.glb https://raw.githubusercontent.com/aws-samples/amazon-sumerian-hosts/mainline2.0/packages/demos-babylon/src/character-assets/animations/adult_female/gesture.glb &&
  $BLENDER -P in/render_gesture.py -- --rig h/fiona/fiona.gltf --idle h/stand_idle.glb --gestures h/gesture.glb \
    --gesture wave --out out/fiona --size 400x500 --step 3 --samples 64 &&
  bash in/pack-webp out/fiona out/fiona-wave.webp 100 72'
bin/blender-box get fiona ./out
```

## change it

- other gestures in the same file: `--gesture` takes any action name in `gesture.glb`. print them with
  `$BLENDER -P` and `[a.name for a in bpy.data.actions]` after importing it.
- other hosts: every host in `adult_female` (cristine, fiona, grace, maya) shares the skeleton, so the same clips
  play on all of them. swap the second argument of `fetch.sh`.
- check stills before a full loop: `--still 1,15,30,45` renders four frames only.
