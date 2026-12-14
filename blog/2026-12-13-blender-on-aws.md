# blender on aws: an ec2 gpu instance that starts like a laptop and never needs ssh

_2026-12-13_

<img src="../docs/assets/fiona-wave.webp" width="360" alt="the amazon sumerian host fiona waving, rendered headless on ec2 on a transparent background">

this is fiona, one of the amazon sumerian hosts, waving. blender put the hosts' wave gesture on top of her idle,
the way the hosts engine plays gestures, and rendered the loop with cycles on an ec2 gpu instance with no monitor. i never opened a
terminal on that instance. the instance has no ssh key, and nothing on the internet can reach the instance. the same instance renders the
asl sign clips for [blender-asl-cheremes-public](https://github.com/BryanChasko/blender-asl-cheremes-public): 157
of them in about 12.5 minutes.

here is how the setup got that way, including the parts that went wrong.

## the cpu was the bottleneck i did not see

the asl project ([blender-asl-cheremes-public](https://github.com/BryanChasko/blender-asl-cheremes-public)) builds
signing hosts for the web. every change to a handshape means re-exporting the clips that use the handshape and rendering
the clips again so a reviewer can compare the clips with human signers. for weeks that ran on a local workstation, and each sign's
renders took a few minutes. the same machine was also running image generation for other projects, so every
render slowed those down too.

moving to a gpu instance was the obvious fix. the first try on a `g5.xlarge` was slower than the workstation: 7 eevee
tiles in 27 minutes. `nvidia-smi` showed 0% the whole time.

## the one flag that matters

i had wrapped blender in `xvfb-run`, the usual advice for headless rendering. xvfb gives blender a fake display,
blender opens an opengl context on that display, and the context is mesa's software renderer. the nvidia gpu sat idle and
nothing logged an error.

the fix is one flag and one missing variable:

```bash
env -u DISPLAY blender -b --factory-startup --gpu-backend vulkan -P job.py
```

with vulkan and no display, the same job rendered 11 tiles in 13 seconds, and the output matched the opengl
render pixel for pixel. after that, all 157 sign clips with their thumbnail rolls and comparison views, 2,669 tiles,
took about 12.5 minutes of gpu time.

## never ssh

the instance is reached only through aws systems manager. a small script, `bin/blender-ec2`, does the whole loop:

1. `up` starts the instance and waits for ssm to report the instance online.
2. `put` tars a folder to s3.
3. `run` sends one shell script with `ssm send-command`. the script pulls the tarball, runs the job, samples ram,
   tars the outputs back to s3 and exits with the job's exit code.
4. `get` pulls the outputs.
5. `down` stops the instance. the disk stays, with blender and every downloaded asset on the disk.

one tarball each way is deliberate. the instance role and the caller each need only get and put on one s3 prefix. that
matters for the next part.

## letting a sandbox drive a gpu

i do much of this work from a browser sandbox, [bryanchasko.com/bench](https://bryanchasko.com/bench), and from
ai coding agents. i do not want either of them able to launch gpu machines. so the instance is launched once, by an
admin, and tagged. the session's role can start, stop and send commands only to instances with that tag, and read
and write one s3 prefix. that role can render all day and still cannot create an instance.

## the instance size is a ram question

to test the setup beyond my own rigs i pulled three outside sources onto the instance:

- the [amazon sumerian hosts](https://github.com/aws-samples/amazon-sumerian-hosts): fiona's idle clip, 24 frames
  in 34 seconds round trip.
- rain from the [blender studio character library](https://studio.blender.org/characters/): an eevee turntable,
  24 frames in 23 seconds.
- mayu from picchu, a fuzzypixel short shared in the
  [nimble studio demo assets](https://github.com/aws-samples/nimblestudio-demo-assets).

<img src="../docs/assets/mayu-garden.webp" width="300" alt="mayu from the fuzzypixel short picchu waving on a garden path">

mayu killed the instance. her render rig subdivides at render time: one surface-deform target goes from 99,152 to
396,608 polygons. on the 16 gb `g5.xlarge` the kernel killed blender with exit 137. capping subdivision at level 1
was not enough: the instance thrashed until ssm gave up after 28 minutes. on a 32 gb `g5.2xlarge` she rendered in 111
seconds with a 21.9 gb peak.

the resize itself taught two more things. aws refuses to change the type of a spot instance, even a stopped one
(`UnsupportedOperation`). and a stopped persistent spot instance still holds spot quota, so the new instance failed with
`MaxSpotInstanceCountExceeded` until i cancelled the old request and terminated the old instance.

## what a cpu instance is good for

i also ran rain on a `c7a.2xlarge`, 8 cpu cores and no gpu. eevee took 676 seconds for 4 frames, about 170
seconds a frame against under one on the a10g. blender fell back to software egl, logged three `EGL_BAD_MATCH`
errors and kept going. cycles on the cpu did the same 4 frames in 16 seconds, faster than the first optix run on
the gpu, which paid for kernel setup. so a cpu instance is right for exports, bake checks, tests and small cycles jobs,
and wrong for anything eevee.

## spot, honestly

spot cost 17 to 45 percent less than on-demand for a `g5.xlarge` on the day i checked, and the savings were not free. one `g5.xlarge` was reclaimed twice in 90 minutes and
again 40 minutes later. another day, no capacity existed for four gpu types in two zones, on-demand included,
until a spot instance appeared three minutes later. a persistent request that stops on interruption makes this
survivable. the disk stays, and the instance comes back with one call. the instance also comes back on its own when capacity
returns, which surprised me the first time.

## ship webp, not png

the thank-you job rendered 36 png frames, 16.3 mb. packing the frames on the instance into one animated webp with `img2webp`
made one 128 kb file, and the whole job tarball 160 kb. every byte that crosses the network costs time, so frames get
compressed before they leave the instance.

## what is next

comfyui runs on the same kind of instance, and the next step is to wire blender render passes (depth, normals, lines)
into controlnet on the gpu that rendered them. on a single a10g they run one after the other: eevee and sdxl both
want the vram.

everything here, the scripts, the iam policies and the lessons, is in
[BryanChasko/blender-on-aws](https://github.com/BryanChasko/blender-on-aws).

_rain rig (cc) blender foundation | studio.blender.org. mayu from picchu by fuzzypixel, an amazon creative team,
cc-by-nc-4.0. fiona from amazon sumerian hosts, cc-by-4.0._

## what the first renders got wrong

the first version of this page had a thank-you sign played raw on fiona's bind pose and turntables of rain and
mayu. the sign looked like a hand at her throat, the two characters stood in their rest poses, and the spinning
made people queasy. the fixes are in the guides: [fiona](../docs/guides/fiona.md) plays gestures additively over
her idle, [rain](../docs/guides/rain.md) is posed through her fk controls with a still camera, and
[mayu](../docs/guides/mayu.md) waves on a garden path that is the hdri projected as ground, composited on the instance.
