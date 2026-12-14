# blender on aws

run blender headless on amazon ec2, drive it from anywhere with the aws cli, an sdk or an agent, and never open
ssh. every character loop, banner and screenshot on this page was made by blender on one `g5.2xlarge` with no
monitor, sent there and fetched back over aws systems manager and amazon s3. the same setup rendered the 157 asl sign clips in
[blender-asl-cheremes-public](https://github.com/BryanChasko/blender-asl-cheremes-public) in about 12.5 minutes.

<table>
  <tr>
    <td width="33%" align="center"><img src="docs/assets/fiona-wave.webp" width="100%" alt="the amazon sumerian host fiona waving, transparent background"></td>
    <td width="33%" align="center"><img src="docs/assets/rain-wave.webp" width="100%" alt="the blender studio character rain waving, transparent background"></td>
    <td width="33%" align="center"><img src="docs/assets/mayu-garden.webp" width="100%" alt="mayu from the fuzzypixel short picchu waving on a garden path"></td>
  </tr>
  <tr>
    <td valign="top"><b>fiona</b>, amazon sumerian hosts. the host engine's wave, added over her idle.<br>
      <a href="docs/guides/fiona.md">guide</a> |
      <a href="https://github.com/aws-samples/amazon-sumerian-hosts">source</a> (cc-by-4.0) |
      <a href="examples/sumerian-host/render_gesture.py">script</a></td>
    <td valign="top"><b>rain</b>, blender studio. posed through her cloudrig fk controls.<br>
      <a href="docs/guides/rain.md">guide</a> |
      <a href="https://studio.blender.org/characters/rain/v4/">source</a> |
      <a href="examples/pose-loop/specs/rain-wave.json">spec</a><br>
      <sub>rain rig (cc) blender foundation | studio.blender.org</sub></td>
    <td valign="top"><b>mayu</b>, picchu by fuzzypixel. feet on an hdri projected as ground.<br>
      <a href="docs/guides/mayu.md">guide</a> |
      <a href="https://github.com/aws-samples/nimblestudio-demo-assets">source</a> (cc-by-nc-4.0) |
      <a href="examples/pose-loop/specs/mayu-wave.json">spec</a></td>
  </tr>
</table>

contributor rules and the command list: [CONTRIBUTING.md](CONTRIBUTING.md). the long-form write-up:
[blog/2026-12-13-blender-on-aws.md](blog/2026-12-13-blender-on-aws.md).

## <img src="docs/assets/banner-opinion.webp" height="56" alt="the opinion">

| job                                                  | box                                          | why                                                                                        |
| ---------------------------------------------------- | -------------------------------------------- | ------------------------------------------------------------------------------------------ |
| production character files, comfyui and sdxl        | `g5.2xlarge` spot, a10g 24 gb, 32 gb ram     | mayu's render rig peaked at 21.9 gb of ram and was killed on 16 gb                         |
| game-ready rigs, glb clips, thumbnails, short loops  | `g5.xlarge` spot, a10g 24 gb, 16 gb ram      | the asl batch box. fiona's idle: 24 frames in 34 s round trip                              |
| glb export, bake checks, tests, small cycles jobs    | cpu box: `t3.large` or `c7a.2xlarge`         | no renderer needed. cycles cpu did 4 frames of rain in 16 s on 8 cores                     |
| eevee or workbench on a cpu box                      | never                                        | software opengl: 170 s a frame against under 1 s on the a10g                               |
| anything amd                                         | none                                         | ec2 has no amd gpu. `g4ad` is retired (launch restrictions since sep 2026, gone aug 2027)  |

the rules that make it work:

1. **vulkan, no display.** `env -u DISPLAY blender -b --factory-startup --gpu-backend vulkan`. no xvfb for renders.
   see [docs/vulkan-headless.md](docs/vulkan-headless.md).
2. **ssm, no ssh.** no key pairs, no inbound rules. commands go through `ssm send-command`, files through s3. see
   [docs/drive-over-ssm.md](docs/drive-over-ssm.md).
3. **spot, persistent, stop on interruption.** the disk survives and one call starts it again. see
   [docs/spot.md](docs/spot.md). when spot has no capacity, `MARKET=ondemand` launches the same box.
4. **launch once, then start and stop.** a launch needs broad permissions. start, run and stop need three narrow
   ones, so a sandbox or an agent session can drive the box without ever creating one. see
   [docs/restricted-session.md](docs/restricted-session.md).
5. **compress on the box.** frames become one animated webp before they leave it. mayu's 48 garden frames left the
   box as one 221 kb file. see [`bin/pack-webp`](bin/pack-webp).

## <img src="docs/assets/banner-start.webp" height="56" alt="start here">

1. provision the box once with an admin role: [docs/provision-gpu-box.md](docs/provision-gpu-box.md), or deploy one
   of the stacks under [`infra/`](infra). first boot to a passing gpu probe took about 2.5 minutes.
2. run jobs with [`bin/blender-box`](bin/blender-box):

```bash
export BOX_ID=<instance-id> BOX_BUCKET=<bucket> BOX_PROFILE=<profile> BOX_REGION=us-west-2
bin/blender-box up                                  # start it and wait for ssm
bin/blender-box put demo ./scenes                   # tar a folder to s3 as job "demo"
bin/blender-box run demo '$BLENDER -P in/render.py -- --out out/'
bin/blender-box get demo ./out                      # pull out/ back
bin/blender-box down                                # stop it, the disk stays
```

3. recreate one of the three loops above from its guide. each guide lists the files to put and the one `run` line.
4. read the lessons before the first big batch: [docs/spot.md](docs/spot.md), [docs/cpu-boxes.md](docs/cpu-boxes.md),
   [docs/comfyui-on-ec2.md](docs/comfyui-on-ec2.md), [docs/assets.md](docs/assets.md).

## <img src="docs/assets/banner-architecture.webp" height="56" alt="architecture">

<img src="docs/assets/architecture.svg" width="100%" alt="architecture: a session drives one ec2 gpu box in a public subnet through aws systems manager and amazon s3, with iam keeping the two roles apart">

drawn with the official [aws architecture icons](https://aws.amazon.com/architecture/icons/) by a stdlib python
script, [`tools/diagram/build_diagram.py`](tools/diagram/build_diagram.py). the numbered arrows are explained in
[docs/architecture.md](docs/architecture.md).

## <img src="docs/assets/banner-iac.webp" height="56" alt="infrastructure as code">

the box in aws cloudformation and in aws cdk, plus an aws sam app that stops it when idle. every sample validates
offline with `make iac` (cfn-lint, `sam validate --lint`,
`sam build`, the function's tests, `cdk synth`). none of them is deployed by this repo.
[docs/infrastructure-as-code.md](docs/infrastructure-as-code.md) has the deploy and delete commands.

<table>
  <tr>
    <th width="33%">aws cloudformation</th>
    <th width="33%">aws cdk (typescript)</th>
    <th width="33%">aws sam</th>
  </tr>
  <tr>
    <td valign="top"><a href="infra/cloudformation/blender-box.yaml">blender-box.yaml</a>: box role, instance profile, launch template, one instance and the narrow driver policy.</td>
    <td valign="top"><a href="infra/cdk/lib/blender-box-stack.ts">blender-box-stack.ts</a>: the same resources, with the user data read from <code>provision/user-data.sh</code>.</td>
    <td valign="top"><a href="infra/sam/template.yaml">template.yaml</a>: a lambda function on an amazon eventbridge schedule that stops the box when blender is idle and the gpu is at 0 percent.</td>
  </tr>
</table>

```yaml
# infra/cloudformation/blender-box.yaml: imdsv2 only, and a persistent spot box that stops, not dies
MetadataOptions:
  HttpTokens: required
  HttpEndpoint: enabled
InstanceMarketOptions: !If
  - IsSpot
  - MarketType: spot
    SpotOptions:
      SpotInstanceType: persistent
      InstanceInterruptionBehavior: stop
  - !Ref AWS::NoValue
```

```typescript
// infra/cdk/lib/blender-box-stack.ts: the box role can read and write job tarballs and nothing else in s3
const boxRole = new iam.Role(this, 'BoxRole', {
  assumedBy: new iam.ServicePrincipal('ec2.amazonaws.com'),
  managedPolicies: [iam.ManagedPolicy.fromAwsManagedPolicyName('AmazonSSMManagedInstanceCore')],
  inlinePolicies: {
    'job-tarballs': new iam.PolicyDocument({
      statements: [
        new iam.PolicyStatement({
          sid: 'JobTarballs',
          actions: ['s3:GetObject', 's3:PutObject', 's3:AbortMultipartUpload'],
          resources: [`arn:${cdk.Aws.PARTITION}:s3:::${bucketName.valueAsString}/blender-box/*`],
        }),
      ],
    }),
  },
});
```

```yaml
# infra/sam/template.yaml: check every 15 minutes, stop only on a clear idle answer
Events:
  CheckEvery15Minutes:
    Type: Schedule
    Properties:
      Schedule: rate(15 minutes)
```

## <img src="docs/assets/banner-mcp.webp" height="56" alt="aws mcp and the api">

the loop is five api calls: start, wait for ssm, send-command, get-command-invocation, stop. three ways to make them:

| from             | how                                                                                       | doc                                    |
| ---------------- | ----------------------------------------------------------------------------------------- | -------------------------------------- |
| a shell          | [`bin/blender-box`](bin/blender-box), the aws cli under the hood                          | [drive-over-ssm.md](docs/drive-over-ssm.md) |
| python           | [`examples/aws-api/box.py`](examples/aws-api/box.py), boto3                               | [aws-api.md](docs/aws-api.md)          |
| a coding agent   | the managed aws mcp server and its `aws___run_script` tool                                | [aws-mcp.md](docs/aws-mcp.md)          |

```json
{
  "mcpServers": {
    "aws-mcp": {
      "command": "uvx",
      "args": ["mcp-proxy-for-aws-cli@latest", "https://aws-mcp.us-east-1.api.aws/mcp",
               "--profile", "my-blender-profile", "--metadata", "AWS_REGION=us-west-2"]
    }
  }
}
```

```bash
$ python3 examples/aws-api/box.py status
state=running type=g5.2xlarge market=on-demand ssm=True
$ python3 examples/aws-api/box.py run 'nvidia-smi -L'
GPU 0: NVIDIA A10G (UUID: GPU-...)
```

point the profile at a role with only [`iam/driver-policy.json`](iam/driver-policy.json) and the agent can start,
render and stop all day, but cannot launch, resize or terminate anything.

## <img src="docs/assets/banner-onbox.webp" height="56" alt="blender on the box">

real screenshots of blender 5.2 lts running on the `g5.2xlarge`, which has no monitor. xvfb gives the interface a
virtual screen, and [`examples/screenshots/blender_ui_shot.py`](examples/screenshots/blender_ui_shot.py) copies
xvfb's framebuffer after each step. the render in the third shot ran on the a10g with cycles optix.

<table>
  <tr>
    <td width="33%"><a href="docs/assets/ui-viewport.webp"><img src="docs/assets/ui-viewport.webp" width="100%" alt="blender viewport on ec2 with the rain rig in pose mode"></a></td>
    <td width="33%"><a href="docs/assets/ui-preferences.webp"><img src="docs/assets/ui-preferences.webp" width="100%" alt="blender preferences on ec2 listing the nvidia a10g as an optix device"></a></td>
    <td width="33%"><a href="docs/assets/ui-render.webp"><img src="docs/assets/ui-render.webp" width="100%" alt="a cycles render of rain on the a10g, shown in blender's image editor"></a></td>
  </tr>
  <tr>
    <td>the rain rig in pose mode, material preview</td>
    <td>preferences, system: optix on the nvidia a10g</td>
    <td>a cycles optix render in the image editor</td>
  </tr>
</table>

```text
$ bin/blender-box status
READY blender=5.2.5 probe_seconds=9 gpu_peak_mib=1258
NVIDIA A10G, 0 %, 0 MiB
```

## <img src="docs/assets/banner-built.webp" height="56" alt="what was built">

| project                                                                                                                | what ran on aws                                                                                                    |
| ---------------------------------------------------------------------------------------------------------------------- | ------------------------------------------------------------------------------------------------------------------ |
| [blender-asl-cheremes-public](https://github.com/BryanChasko/blender-asl-cheremes-public)                              | asl sign clips on amazon sumerian host rigs: glb export, bake checks, thumb rolls and comparison renders, 157 clips |
| [pumpkin-carve](https://github.com/BryanChasko/pumpkin-carve)                                                          | a procedural jack-o-lantern built from annotated python. the headless scripts run as `run` jobs unchanged           |
| [aws-user-group-cloud-del-norte-logo-in-3d](https://github.com/chasko-labs/aws-user-group-cloud-del-norte-logo-in-3d) | the cloud del norte star logo as a babylon.js web component, the same glb-to-browser path the sign clips take       |
| this page                                                                                                              | the three loops, the eight section banners ([`render_banner.py`](examples/banners/render_banner.py)) and the screenshots |

| path                         | holds                                                                             |
| ---------------------------- | --------------------------------------------------------------------------------- |
| `bin/blender-box`            | up, put, run, get, down, status for one box over ssm and s3                       |
| `bin/pack-webp`              | png frames to one animated webp, run on the box                                   |
| `provision/`                 | one-time spot or on-demand launch, and the first-boot user data                   |
| `infra/`                     | the cloudformation, cdk and sam samples                                           |
| `iam/`                       | the box role policy and the narrow driver policy                                  |
| `examples/`                  | posed loops, sumerian host gestures, banners, screenshots, the boto3 driver, asl  |
| `docs/` and `docs/guides/`   | the procedures and lessons, one topic per file, and one guide per asset           |
| `tools/diagram/`             | the architecture diagram generator                                                |

not covered yet: `g6` (nvidia l4) with vulkan, a timed sdxl render on ec2, a blender-pass-to-controlnet graph on
ec2, and windows instances with the blender gui over a remote desktop.

## <img src="docs/assets/banner-lessons.webp" height="56" alt="best practices">

boxes and money:

- **eevee needs the gpu backend asked for by name.** without `--gpu-backend vulkan`, or with xvfb, blender renders
  on mesa's software path and never errors. probe every new box with `nvidia-smi` sampling during a render.
- **size ram for render-time subdivision, not for the viewport.** a rig that opens fine can multiply its polygons at
  render time (one surface-deform target on mayu went from 99,152 to 396,608 polygons). `--simplify 1` was not enough on 16 gb.
- **spot instances cannot be resized.** a stopped spot box refused `--instance-type` with `UnsupportedOperation`.
  pick 32 gb when unsure.
- **spot capacity runs out.** `g5.2xlarge` spot returned `InsufficientInstanceCapacity` in us-west-2 on
  2026-12-13. launch on-demand for the session and terminate it after; keep the stopped spot box for later.
- **stopped persistent spot boxes hold spot quota.** a second launch failed with `MaxSpotInstanceCountExceeded`
  until the first box's request was cancelled.
- **cancel the spot request before you terminate.** a persistent request replaces a terminated instance.
- **`TimedOut` in ssm does not mean the process stopped.** blender can still be thrashing on the box. check
  `status` before the next job.
- **one tarball each way.** get and put on one prefix is all either role needs, and the keys never collide.

posing and animation:

- **pose through the rig's controls, never the bind pose.** production rigs open in their rest pose (a t-pose or
  an a-pose). switch the arms to fk on the rig's properties bone, then key the fk controls.
- **probe the axes before you pose.** four stills with one bone turned 60 degrees on x, then z, show which way the
  arm goes. left and right are often mirrored.
- **play gestures the way their engine does.** sumerian host gestures are additive over the idle. played raw on
  the bind pose, the thank-you sign looked like a hand at the throat.
- **no turntables.** move the character, keep the camera still. a spinning loop is hard to watch.
- **loop on a sine.** `sin(2 pi (cycles t / frames + phase))` ends where it starts, so the loop has no seam.
- **sample stills at the quarter points.** a contact sheet at the zero crossings of a swing looks frozen.
- **costume hides limbs.** mayu's poncho covers hanging arms. pick a pose that reads in the silhouette.

images:

- **webp first, then gif, then png, never jpg.** pack on the box. github plays animated webp inline.
- **transparent film for characters.** a transparent webp sits on github's light and dark themes alike. add a
  shadow catcher so the feet still touch something.
- **ground the character in an hdri with a projection, not a backdrop.** project the hdri onto a floor disc at
  the photo's capture height, render the plate once, render the character on transparent film, and composite on
  the box. her feet land on the path.
- **gif and webp loops stay small with few frames and a held frame rate.** 48 frames at 66 ms (15 fps) is a smooth
  two to three second loop. drop to every third source frame before you drop resolution.
- **crop to the content.** the banners take their width from the title and emblem, so nothing clips and no half
  of the image is empty.
- **headless interface screenshots need xvfb's framebuffer.** blender's own screenshot came back black under xvfb,
  and amazon linux 2023 has no xwd or imagemagick. `Xvfb -fbdir` writes the screen to a file in xwd format;
  [`xwd2png.py`](examples/screenshots/xwd2png.py) converts it with pillow.

assets:

- **`--enable-autoexec` for production rigs.** their ui scripts build drivers at load.
- **old rigs open with warnings.** picchu's 3.2-era rig logged 14 dependency cycles in 5.2 and rendered correctly.
- **check how a repo stores binaries.** the sumerian hosts assets are plain git blobs: `media.githubusercontent.com`
  returns 404 for them, `raw.githubusercontent.com` serves them.
- **credit every asset the way its page says,** and keep non-commercial assets (cc-by-nc-4.0) out of paid work.
