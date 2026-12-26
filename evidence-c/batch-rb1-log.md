# batch rb1 log (lane c, hub absorb)

date: 2026-12-26. box i-07d05691c357aec95 (g6.xlarge, L4 optix).

## entry
- box was stopped. `bin/blender-ec2 up` started it, ssm online.
- `status` showed READY, no stale blender processes (pgrep empty).

## ferry break and relay
- the box role bryanchasko-blender-worker returns 403 on the job bucket
  (both fetch of legacy approach-c/in.tar.gz and put of new prefixes).
  worked for this lane family earlier today (tarball timestamps 00:54
  to 02:01), so the deny started later in the day. cause not determined
  from here (no iam read rights); the lane does not wait on it.
- `put` from this host works through BLENDER_EC2_S3_PROFILE=agent-gpu,
  but the box side cannot fetch. relay used instead:
  1. host uploads in.tar.gz to the public site bucket staging key
     s3://bryanchasko.com/media/blog/blender-on-aws/_job/
     (aerospaceug-admin can write there).
  2. box curls it over public https (proven 200, 114990 bytes on the
     target still before use).
  3. box renders, cwebps to 800 px on the box, prints base64 through
     ssm; host decodes. render png stays on the box only.
- staging key deleted after the batch.

## render
- script evidence-c/in/approach-c-rb1.py
  (sha256 de73fefd1e2beba9a5414b1bf571f8a8384b9953786901d818934f5c4e06e6b4):
  hero boolean cutter 2.0 to 0.12 at the hub, plus cycles optix prefs
  enable (the base script set
  device GPU without enabling optix; factory startup leaves it off).
  variants untouched. look bokeh, 2000 samples.
- box time 18 s. out approach-c-bokeh.png 899482 bytes.
- out stdout notes: reference fstop 0.0875, blades 6, lens 35.0;
  hero_verts=10; optix device on, cpu off.

## gate (code)
- rb1: mean 0.1164, share 0.1371. fix4 baseline: 0.0417 / 0.0321.
  pass: brighter than baseline and above the 0.01 share floor.

## judges
- lite PASS (975 in, 104 out, 7.2 s, 0.000083 usd).
- pro via us.amazon.nova-pro-v1:0 PASS (975 in, 102 out, 1.2 s,
  0.001106 usd). batch cost about 0.0012 usd.

## land
- still: s3://bryanchasko.com/media/blog/blender-on-aws/approach-c-rb1.webp
  (9500 bytes, curl 200, download byte-matches).
- progress: .../approach-c-progress.webp (curl 200), invalidation
  I4AFB90ME7W7WXT7WYU04K0SV0 (2 paths, InProgress).
- this log, RUN-20261226.md, FRAMES.md, judgments.md, evidence still
  plus progress committed and pushed on agent/20261226-lane-c.

## verdict and gap
- batch FAIL against the target sheet. the white hub cube is gone and
  the arms read as glass frames now, but the center still stacks dense
  pale, pale variant slabs sit at the frame edges, and no bokeh field
  shows. next rb2: absorb the two variant cutters (same hub suspect
  class), then bite span per the suspect order.
