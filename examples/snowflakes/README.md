# snowflakes: seeded procedural stills

christmas demo art for the builder center post. seventeen stills, no
animated webp: eleven top looks, six unique flakes from seeds
`11 22 33 44 55 66` plus a five-stage growth sequence of seed `7`
that reads as animation when the stills sit in a row, plus six glow
looks from those same six seeds.

## run

```bash
export BLENDER_EC2_INSTANCE_ID=<instance-id> BLENDER_EC2_PROFILE=aerospaceug-admin BLENDER_EC2_REGION=us-west-2 \
  BLENDER_EC2_BUCKET=<bucket> BLENDER_EC2_BUCKET_REGION=us-east-1 BLENDER_EC2_S3_PROFILE=aerospaceug-admin \
  BLENDER_EC2_PREFIX=blender-ec2
bin/blender-ec2 up
bin/blender-ec2 put snowflakes-xmas-01 examples/snowflakes
bin/blender-ec2 run snowflakes-xmas-01 '$BLENDER -P in/snowflakes.py -- --outdir out --size 900 --look all'
bin/blender-ec2 get snowflakes-xmas-01 /tmp/snowflakes-out
bin/blender-ec2 down
```

`snowflakes.py` takes `--outdir`, `--size`, `--look`. every arm set is
six-fold symmetric inside one flake. seeds differ between flakes.
each flake stays unique, reproducible from the seed alone. `--look top`
renders eleven stills, `--look glow` renders six, `--look all` renders
seventeen.

## method

the hand-modeling tutorial from [Ryan King Art](https://www.youtube.com/@RyanKingArt)
builds one flake: thin plane, mirror half with clipping, extruded
branch points, empty plus array object-offset around center, merge by
distance, extrude thickness, small bevel, smooth shade, weighted normal,
icy blue material with noise into roughness plus
metallic up. the script runs each step with seed values in place of
mouse moves.
video: [hand-modeled snowflake](https://www.youtube.com/watch?v=nBA6cGFj4ag).

the generator tutorial from [Photini By Design](https://www.youtube.com/@PhotiniByDesign)
instances grids on a six-point circle, poisson scatter, randomized
rotation plus scale, exposed points count, seed pattern, rotation,
emission material, realized plus applied. the script exposes seed plus
stage on the command line, the headless form of those modifier inputs,
renders icy principled with a touch of emission for headless readability.
video: [nodes snowflake generator](https://www.youtube.com/watch?v=re37o7JFku8).

the script runs headless with factory startup, prints one line per
still, exits nonzero on failure, renders through the eevee vulkan path
in [gpu rendering](../../docs/gpu-rendering.md).
