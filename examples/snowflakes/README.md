# snowflakes: seeded procedural stills

christmas demo art for the builder center post. eleven stills, no
animated webp: six unique flakes from seeds `11 22 33 44 55 66`, plus
a five-stage growth sequence of seed `7` that reads as animation when
the stills sit in a row.

## run

```bash
export BLENDER_EC2_INSTANCE_ID=<instance-id> BLENDER_EC2_PROFILE=aerospaceug-admin BLENDER_EC2_REGION=us-west-2 \
  BLENDER_EC2_BUCKET=<bucket> BLENDER_EC2_BUCKET_REGION=us-east-1 BLENDER_EC2_S3_PROFILE=aerospaceug-admin \
  BLENDER_EC2_PREFIX=blender-ec2
bin/blender-ec2 up
bin/blender-ec2 put snowflakes-xmas-01 examples/snowflakes
bin/blender-ec2 run snowflakes-xmas-01 '$BLENDER -P in/snowflakes.py -- --outdir out --size 900'
bin/blender-ec2 get snowflakes-xmas-01 /tmp/snowflakes-out
bin/blender-ec2 down
```

`snowflakes.py` takes `--outdir` plus `--size`. every arm set is
six-fold symmetric inside one flake. seeds differ between flakes.
each flake stays unique, reproducible from the seed alone.

## method

two community paths cover this subject. a mesh-modeling tutorial
builds one flake by hand: [model snowflakes by hand](https://www.youtube.com/watch?v=nBA6cGFj4ag).
a geometry-nodes tutorial builds a parametric generator: [nodes generator](https://www.youtube.com/watch?v=re37o7JFku8).

this job takes a third path, scripted seeded mesh. hand modeling
does not scale to variants. a node graph needs versioning alongside
the post. the script runs headless with factory startup, prints one
line per still, exits nonzero on failure, renders through the eevee
vulkan path in [gpu rendering](../../docs/gpu-rendering.md).
