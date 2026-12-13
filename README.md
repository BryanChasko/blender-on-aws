# blender on aws

run blender headless on amazon ec2, drive it from anywhere with the aws cli, and never open ssh. this is the setup
behind the asl signing hosts in
[blender-asl-cheremes-public](https://github.com/BryanChasko/blender-asl-cheremes-public): 157 sign clips
rendered on one gpu in about 12.5 minutes (2,669 tiles), where a workstation cpu had spent a few minutes per sign.

<table>
  <tr>
    <td width="33%"><img src="docs/assets/thank-you-fiona.webp" width="100%" alt="the amazon sumerian host fiona signing thank-you, rendered headless on ec2"></td>
    <td width="33%"><img src="docs/assets/rain-turntable.webp" width="100%" alt="turntable of the blender studio character rain"></td>
    <td width="33%"><img src="docs/assets/mayu-turntable.webp" width="100%" alt="turntable of mayu from the fuzzypixel short picchu"></td>
  </tr>
</table>

_rendered on one `g5.2xlarge` over ssm: fiona from [amazon sumerian hosts](https://github.com/aws-samples/amazon-sumerian-hosts)
signing thank-you (clip from blender-asl-cheremes-public), rain rig (cc) blender foundation | studio.blender.org,
mayu from picchu by fuzzypixel ([nimble studio demo assets](https://github.com/aws-samples/nimblestudio-demo-assets),
cc-by-nc-4.0). details in [docs/assets.md](docs/assets.md)._

contributor rules and the command list: [CONTRIBUTING.md](CONTRIBUTING.md).

## the opinion

| job                                                  | box                                          | why                                                                                        |
| ---------------------------------------------------- | -------------------------------------------- | ------------------------------------------------------------------------------------------ |
| production character files, comfyui and sdxl         | `g5.2xlarge` spot, a10g 24 gb, 32 gb ram     | mayu's render rig peaked at 21.9 gb of ram and was killed on 16 gb                         |
| game-ready rigs, glb clips, thumbnails, turntables   | `g5.xlarge` spot, a10g 24 gb, 16 gb ram      | the asl batch box. fiona's idle: 24 frames in 34 s round trip                              |
| glb export, bake checks, tests, small cycles jobs    | cpu box: `t3.large` or `c7a.2xlarge`         | no renderer needed. cycles cpu did 4 frames of rain in 16 s on 8 cores                     |
| eevee or workbench on a cpu box                      | never                                        | software opengl: 170 s a frame against under 1 s on the a10g                               |
| anything amd                                         | none                                         | ec2 has no amd gpu. `g4ad` is retired (launch restrictions since sep 2026, gone aug 2027)  |

the rules that make it work:

1. **vulkan, no display.** `env -u DISPLAY blender -b --factory-startup --gpu-backend vulkan`. no xvfb. see
   [docs/vulkan-headless.md](docs/vulkan-headless.md).
2. **ssm, no ssh.** no key pairs, no inbound rules. commands go through `ssm send-command`, files through s3. see
   [docs/drive-over-ssm.md](docs/drive-over-ssm.md).
3. **spot, persistent, stop on interruption.** the disk survives and one call starts it again. see
   [docs/spot.md](docs/spot.md).
4. **launch once, then start and stop.** a launch needs broad permissions. start, run and stop need three narrow
   ones, so a sandbox or an agent session can drive the box without ever creating one. see
   [docs/restricted-session.md](docs/restricted-session.md).
5. **compress on the box.** frames become one animated webp before they leave it. the thank-you job's 16.3 mb of png
   became one 128 kb webp, 160 kb for the whole job tarball. see [`bin/pack-webp`](bin/pack-webp).

## start here

1. provision the box once with an admin role: [docs/provision-gpu-box.md](docs/provision-gpu-box.md). first boot to
   a passing gpu probe took about 2.5 minutes.
2. run jobs with [`bin/blender-box`](bin/blender-box):

```bash
export BOX_ID=<instance-id> BOX_BUCKET=<bucket> BOX_PROFILE=<profile> BOX_REGION=us-west-2
bin/blender-box up                                  # start it and wait for ssm
bin/blender-box put demo ./scenes                   # tar a folder to s3 as job "demo"
bin/blender-box run demo '$BLENDER -P in/render.py -- --out out/'
bin/blender-box get demo ./out                      # pull out/ back
bin/blender-box down                                # stop it, the disk stays
```

3. practice on free rigs: [docs/assets.md](docs/assets.md) covers sumerian hosts, the blender studio character
   library and the nimble studio demo assets, each with a one-command example.
4. read the lessons before the first big batch: [docs/spot.md](docs/spot.md), [docs/cpu-boxes.md](docs/cpu-boxes.md),
   [docs/comfyui-on-ec2.md](docs/comfyui-on-ec2.md).

## what was built this way

| project                                                                                                                | what ran on aws                                                                                                    |
| ---------------------------------------------------------------------------------------------------------------------- | ------------------------------------------------------------------------------------------------------------------ |
| [blender-asl-cheremes-public](https://github.com/BryanChasko/blender-asl-cheremes-public)                              | asl sign clips on amazon sumerian host rigs: glb export, bake checks, thumb rolls and comparison renders, 157 clips |
| [pumpkin-carve](https://github.com/BryanChasko/pumpkin-carve)                                                          | a procedural jack-o-lantern built from annotated python. the headless scripts run as `run` jobs unchanged           |
| [aws-user-group-cloud-del-norte-logo-in-3d](https://github.com/chasko-labs/aws-user-group-cloud-del-norte-logo-in-3d) | the cloud del norte star logo as a babylon.js web component, the same glb-to-browser path the sign clips take       |

## layout

| path                      | holds                                                                            |
| ------------------------- | -------------------------------------------------------------------------------- |
| `bin/blender-box`         | up, put, run, get, down, status for one box over ssm and s3                      |
| `bin/pack-webp`           | png frames to one animated webp, run on the box                                  |
| `provision/launch.sh`     | one-time persistent spot (or on-demand) launch with tags, disk and imdsv2        |
| `provision/user-data.sh`  | first boot: blender 5.2 lts, its libraries, vulkan, webp tools, a probe render   |
| `iam/`                    | the box role policy and the narrow driver policy                                 |
| `examples/`               | sumerian host render, any-.blend turntable, the asl sign chain                   |
| `docs/`                   | the procedures and the lessons, one topic per file                               |
| `blog/`                   | the long-form write-up                                                           |

## not covered yet

- `g6` (nvidia l4) with vulkan. only `g5` was measured.
- a timed sdxl render on ec2, and a blender-pass-to-controlnet graph on ec2.
- windows instances and the blender gui over a remote desktop.

## best practices we learned the hard way

- **eevee needs the gpu backend asked for by name.** without `--gpu-backend vulkan`, or with xvfb, blender renders
  on mesa's software path and never errors. probe every new box with `nvidia-smi` sampling during a render.
- **size ram for render-time subdivision, not for the viewport.** a rig that opens fine can multiply its polygons at
  render time (one surface-deform target on mayu went from 99,152 to 396,608 polygons). `--simplify 1` was not enough on 16 gb.
- **spot instances cannot be resized.** a stopped spot box refused `--instance-type` with `UnsupportedOperation`.
  pick 32 gb when unsure.
- **stopped persistent spot boxes hold spot quota.** a second launch failed with `MaxSpotInstanceCountExceeded`
  until the first box's request was cancelled.
- **cancel the spot request before you terminate.** a persistent request replaces a terminated instance.
- **`TimedOut` in ssm does not mean the process stopped.** blender can still be thrashing on the box. check
  `status` before the next job.
- **one tarball each way.** get and put on one prefix is all either role needs, and the keys never collide.
- **webp first, then gif, then png, never jpg.** pack on the box. 36 png frames (16.3 mb) became one 128 kb webp.
- **`--enable-autoexec` for production rigs.** their ui scripts build drivers at load.
- **old rigs open with warnings.** picchu's 3.2-era rig logged 14 dependency cycles in 5.2 and rendered correctly.
- **check how a repo stores binaries.** the sumerian hosts assets are plain git blobs: `media.githubusercontent.com`
  returns 404 for them, `raw.githubusercontent.com` serves them.
