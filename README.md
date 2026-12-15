# blender on aws

render with blender on an amazon ec2 gpu instance. the steps below launch the instance, send a scene, render on
the gpu, then copy the frames back. commands go through aws systems manager, files through amazon s3, so the
instance needs no ssh key, no open port.

## start here: cpu work

most blender work does not need a gpu. rigging, animation, grease pencil, glb export, file conversion: these run on a
cpu instance for cents an hour. measured 2026-12-15 on one `c7a.2xlarge` (8 amd cores, on-demand), blender 5.2.5:

| job                                                        | result                 |
| ---------------------------------------------------------- | ---------------------- |
| 32-sided arm, subdivided, 3-bone armature, automatic weights | 0.2 s                  |
| 48-frame pose bake on every bone                           | under 0.1 s            |
| glb export with animation                                  | 0.4 s, 180 kb          |
| grease pencil stroke, 4 frames at 600x720, eevee on mesa   | 22.9 s                 |

use the cpu path for rigging, animation, grease pencil, glb export, conversions. eevee on the cpu runs far slower
than on the gpu, so a long grease pencil sequence belongs on the gpu path. the gpu path below covers eevee, cycles
optix, production renders. commands: [docs/cpu-instances.md](docs/cpu-instances.md). gpu rebuild, removal: [docs/runbook.md](docs/runbook.md).

<table>
  <tr>
    <td width="33%" align="center"><img src="docs/assets/fiona-wave.webp" width="100%" alt="the amazon sumerian host fiona waving, transparent background"></td>
    <td width="33%" align="center"><img src="docs/assets/rain-wave.webp" width="100%" alt="the blender studio character rain waving, transparent background"></td>
    <td width="33%" align="center"><img src="docs/assets/mayu-garden.webp" width="100%" alt="mayu from the fuzzypixel short picchu waving on a garden path"></td>
  </tr>
  <tr>
    <td valign="top"><b>fiona</b>, amazon sumerian hosts: a gesture layered over the idle.<br>
      <a href="docs/guides/fiona.md">guide</a> |
      <a href="https://github.com/aws-samples/amazon-sumerian-hosts">source</a> (cc-by-4.0)</td>
    <td valign="top"><b>rain</b>, blender studio: a pose through the rig's fk controls.<br>
      <a href="docs/guides/rain.md">guide</a> |
      <a href="https://studio.blender.org/characters/rain/v4/">source</a><br>
      <sub>rain rig (cc) blender foundation | studio.blender.org</sub></td>
    <td valign="top"><b>mayu</b>, picchu by fuzzypixel: an hdri projected as ground.<br>
      <a href="docs/guides/mayu.md">guide</a> |
      <a href="https://github.com/aws-samples/nimblestudio-demo-assets">source</a> (cc-by-nc-4.0)</td>
  </tr>
</table>

every loop renders on a `g5.2xlarge` with cycles on optix. the loops above are gpu work; the cpu path comes first in this readme. each guide lists the input files with the one command
that reproduces the loop.

## <img src="docs/assets/banner-choose.webp" height="56" alt="1. choose an instance">

| job                                                                  | amazon ec2 instance                 | renderer                         |
| -------------------------------------------------------------------- | ----------------------------------- | -------------------------------- |
| production character files, render-time subdivision, comfyui with sdxl | `g5.2xlarge`: a10g 24 gb, 32 gb ram | cycles optix, eevee vulkan       |
| game-ready rigs, glb clips, thumbnails, short loops                  | `g5.xlarge`: a10g 24 gb, 16 gb ram  | cycles optix, eevee vulkan       |
| glb export, bake checks, tests, small cycles jobs                    | `t3.large` or `c7a.2xlarge`, no gpu | cycles cpu                       |
| eevee or workbench without a gpu                                     | none                                | mesa software opengl, about 170 times slower |

take `g5.2xlarge` when unsure. a spot instance cannot change type later. mayu's render rig needs 21.9 gb of ram.
ec2 offers no amd gpu instance for this work: `g4ad` is retired. cpu instances:
[docs/cpu-instances.md](docs/cpu-instances.md).

## <img src="docs/assets/banner-provision.webp" height="56" alt="2. provision">

an admin role runs these steps once:

1. check the spot quota. pick a subnet with a route out: [docs/provision-gpu-instance.md](docs/provision-gpu-instance.md).
2. launch the instance with the script, or deploy the aws cloudformation stack or the aws cdk stack under
   [`infra/`](infra):

   ```bash
   provision/launch.sh <admin-profile> us-west-2 <subnet-id> <instance-profile-name> g5.2xlarge blender-ec2
   ```

3. wait for first boot. the user data installs blender 5.2 lts, then renders a gpu probe. first boot takes about
   2.5 minutes.
4. give each operator role [`iam/driver-policy.json`](iam/driver-policy.json). the policy allows start, stop,
   run-command on instances tagged `gpu-pool=true`, plus get, put on one s3 prefix. nothing else.
   [docs/restricted-session.md](docs/restricted-session.md) explains the admin-operator split.

## <img src="docs/assets/banner-run.webp" height="56" alt="3. run a job">

```bash
export BLENDER_EC2_INSTANCE_ID=<instance-id> BLENDER_EC2_BUCKET=<bucket> \
  BLENDER_EC2_PROFILE=<profile> BLENDER_EC2_REGION=us-west-2
bin/blender-ec2 up                                  # start the instance, wait for ssm
bin/blender-ec2 status                              # READY line, gpu use
bin/blender-ec2 put demo ./scenes                   # folder -> s3 as job "demo"
bin/blender-ec2 run demo '$BLENDER -P in/render.py -- --out out/'
bin/blender-ec2 get demo ./out                      # out/ back from s3
bin/blender-ec2 down                                # stop the instance; the disk stays
```

`$BLENDER` expands to `env -u DISPLAY blender -b --factory-startup --gpu-backend vulkan --python-exit-code 1`.
the backend flag covers eevee, workbench, the interface. cycles selects optix in the job script. a wrong setting
renders on the cpu with no error. probe every new instance: [docs/gpu-rendering.md](docs/gpu-rendering.md).

[`bin/pack-webp`](bin/pack-webp) packs frames on the instance before the frames cross the network. mayu's 48
frames leave as one 221 kb animated webp. the ssm loop, output limits, timeouts:
[docs/drive-over-ssm.md](docs/drive-over-ssm.md).

<table>
  <tr>
    <td width="33%"><a href="docs/assets/ui-viewport.webp"><img src="docs/assets/ui-viewport.webp" width="100%" alt="blender viewport on ec2 with the rain rig in pose mode"></a></td>
    <td width="33%"><a href="docs/assets/ui-preferences.webp"><img src="docs/assets/ui-preferences.webp" width="100%" alt="blender preferences on ec2 listing the nvidia a10g as an optix device"></a></td>
    <td width="33%"><a href="docs/assets/ui-render.webp"><img src="docs/assets/ui-render.webp" width="100%" alt="a cycles render of rain on the a10g, shown in blender's image editor"></a></td>
  </tr>
  <tr>
    <td>the rain rig in pose mode on the instance</td>
    <td>cycles devices: optix on the a10g</td>
    <td>a cycles optix render</td>
  </tr>
</table>

<sub>the interface runs on xvfb for these screenshots only. [`examples/screenshots`](examples/screenshots) holds the capture script.</sub>

## <img src="docs/assets/banner-spot.webp" height="56" alt="4. use spot">

the launch script requests persistent spot that stops on interruption. the disk survives. `up` starts the
instance again.

| event                                  | action                                                                 |
| -------------------------------------- | ---------------------------------------------------------------------- |
| `InsufficientInstanceCapacity`         | retry in a few minutes, or launch in a subnet in another zone          |
| `MaxSpotInstanceCountExceeded`         | running spot instances fill the vcpu quota: stop or remove one first   |
| the instance type is wrong             | launch a new instance. spot instances cannot change type               |
| removing an instance                   | cancel the spot request first, then terminate                          |
| a session ends                         | `down`. a user stop also keeps the spot request from restarting the instance |

`MARKET=ondemand` skips the capacity wait at a higher hourly price. reserve on-demand for deadlines.
[docs/spot.md](docs/spot.md) holds the full procedure.

## <img src="docs/assets/banner-automate.webp" height="56" alt="5. automate">

| tool                     | purpose                                                                   | file                                                                             |
| ------------------------ | ------------------------------------------------------------------------- | -------------------------------------------------------------------------------- |
| aws cloudformation       | the instance: role, instance profile, launch template, instance, driver policy | [`infra/cloudformation/blender-ec2.yaml`](infra/cloudformation/blender-ec2.yaml) |
| aws cdk (typescript)     | the same resources                                                        | [`infra/cdk/lib/blender-ec2-stack.ts`](infra/cdk/lib/blender-ec2-stack.ts)       |
| aws sam                  | a lambda function on a 15-minute schedule that stops an idle instance     | [`infra/sam/template.yaml`](infra/sam/template.yaml)                             |
| boto3                    | up, run, down from python                                                 | [`examples/aws-api/instance.py`](examples/aws-api/instance.py)                   |
| aws mcp server           | the same calls from a coding agent through `aws___run_script`             | [docs/aws-mcp.md](docs/aws-mcp.md)                                               |

`make iac` validates the three templates offline: cfn-lint, `sam validate --lint`, `sam build` with the function
tests, `cdk synth`. deploy commands, delete commands: [docs/infrastructure-as-code.md](docs/infrastructure-as-code.md).
api calls with the matching iam actions: [docs/aws-api.md](docs/aws-api.md).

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

attach only the driver policy to the role behind that profile. the agent can then start, render, stop. the agent
cannot launch, resize or terminate an instance.

## <img src="docs/assets/banner-architecture.webp" height="56" alt="architecture">

<img src="docs/assets/architecture.svg" width="100%" alt="architecture: an operator session drives one ec2 gpu instance in a public subnet through aws systems manager with amazon s3, iam keeping the two roles apart">

one amazon ec2 instance sits in a public subnet with no inbound rules. aws systems manager carries the commands.
amazon s3 carries the files. iam keeps the driver role apart from the instance role. the numbered arrows:
[docs/architecture.md](docs/architecture.md). a private subnet needs vpc endpoints plus a pre-built image:
[docs/scope.md](docs/scope.md#a-private-subnet).

## <img src="docs/assets/banner-examples.webp" height="56" alt="examples">

| example                                                        | shows                                                                    |
| -------------------------------------------------------------- | ------------------------------------------------------------------------ |
| [`examples/pose-loop`](examples/pose-loop)                     | pose a production rig through the rig controls, loop the pose, ground the character in an hdri |
| [`examples/sumerian-host`](examples/sumerian-host)             | play amazon sumerian host clips, gestures the way the hosts engine does  |
| [`examples/asl-sign`](examples/asl-sign)                       | export an asl sign from [blender-asl-cheremes-public](https://github.com/BryanChasko/blender-asl-cheremes-public), play the sign on a host |
| [`examples/open-blend`](examples/open-blend)                   | fetch a free character file, render the file                             |
| [`examples/banners`](examples/banners)                         | the section banners on this page                                         |
| [`examples/screenshots`](examples/screenshots)                 | capture the blender interface on an instance with no monitor             |
| [`examples/aws-api`](examples/aws-api)                         | the boto3 driver                                                         |

free assets with licenses: [docs/assets.md](docs/assets.md). comfyui on the same instance:
[docs/comfyui-on-ec2.md](docs/comfyui-on-ec2.md). contributing: [CONTRIBUTING.md](CONTRIBUTING.md).

## <img src="docs/assets/banner-lessons.webp" height="56" alt="best practices">

the instance:

- probe the gpu on every new instance, every new image. a misconfigured render falls back to the cpu or to
  software opengl with no error.
- size ram for render-time subdivision, not for the viewport. mayu's surface-deform target grows from 99,152 to
  396,608 polygons at render time. the file peaks at 21.9 gb.
- `TimedOut` from ssm does not stop the process. check `status` before the next job.
- keep caches under `/root/jobs`. a full root disk breaks ssm, even `echo`.
- move one tarball each way on one prefix. get, put are the only s3 actions either role needs.

posing:

- pose through the rig controls. production rigs open in the rest pose. switch the arms to fk on the rig's
  properties bone, then key the fk bones.
- find each bone's rotation axis with four test stills before posing. the left side often mirrors the right.
- play gestures the way the source engine does. sumerian host gestures are additive over the idle.
- keep the camera still. move the character instead.
- loop on `sin(2 pi (cycles t / frames + phase))` for a seamless loop. check stills at the quarter points of a
  cycle, not at the zero crossings.
- check the silhouette. a costume can hide a limb: mayu's poncho covers hanging arms.

images:

- webp first, then gif, then png, never jpg. pack frames on the instance.
- render characters on a transparent film with a shadow catcher. a transparent loop sits on both github themes.
- to stand a character in a photo, project the hdri onto a floor at the photo's capture height. render that plate
  once. render the character on transparent film. composite on the instance.
- 48 frames at 66 ms makes a smooth loop. drop to every third source frame before dropping resolution.

assets:

- open production rigs with `--enable-autoexec`. the rig scripts build drivers at load.
- fetch the sumerian hosts assets from `raw.githubusercontent.com`. the assets are plain git blobs.
  `media.githubusercontent.com` returns 404 for them.
- credit each asset the way the asset page asks. keep cc-by-nc-4.0 assets out of paid work.
