# runbook: the gpu instance, from nothing

this page covers the gpu instance end to end: what exists, how to use the instance, how to rebuild the instance from
this repo, how to remove the instance. the repo is the recovery source. no image or snapshot holds the instance state, so a
rebuild runs the install again from [provision/user-data.sh](../provision/user-data.sh).

verified 2026-12-15 by the commands in the sections marked "rebuilt". the previous instance (`g5.2xlarge`) was
terminated after the rebuild passed.

## what exists

| item | value |
| --- | --- |
| account | the dns account. profile `aerospaceug-admin`, region `us-west-2` |
| instance | one `g6.xlarge` spot, persistent, stop on interruption |
| tags | `Name=blender-on-aws-gpu`, `Project=blender-on-aws`, `gpu-pool=true` |
| instance profile | `bryanchasko-blender-worker`: ssm, plus get or put on the job prefix only |
| bucket | `<bucket>` in us-east-1, job prefix `run-blender/samples/` |
| instance id | not stored in this repo. the command below finds the id |

find the instance id:

```bash
aws ec2 describe-instances --profile aerospaceug-admin --region us-west-2 \
  --filters Name=tag:Name,Values=blender-on-aws-gpu Name=instance-state-name,Values=pending,running,stopping,stopped \
  --query 'Reservations[].Instances[].[InstanceId,State.Name]' --output text
```

`make state` lists each instance, each spot request in both accounts in both regions. the gpu instance is in that list.

## daily use

```bash
export BLENDER_EC2_INSTANCE_ID=<instance-id> BLENDER_EC2_PROFILE=aerospaceug-admin BLENDER_EC2_REGION=us-west-2 \
  BLENDER_EC2_BUCKET=<bucket> BLENDER_EC2_BUCKET_REGION=us-east-1 BLENDER_EC2_S3_PROFILE=aerospaceug-admin \
  BLENDER_EC2_PREFIX=run-blender/samples
bin/blender-ec2 up        # start, wait for ssm
bin/blender-ec2 status    # READY line
bin/blender-ec2 run <job> '<command>'
bin/blender-ec2 get <job> <dir>
bin/blender-ec2 down      # stop. the disk stays, about 8 dollars a month for 100 gb
```

after each job, remove the two tarballs of that job from the job prefix. the instance role cannot delete them:

```bash
aws s3 rm s3://<bucket>/run-blender/samples/<job>/ --recursive --profile aerospaceug-admin --region us-east-1
```

## rebuild from nothing

use this when the instance is gone, terminated, or has a damaged disk.

1. check the spot quota. `all g and vt spot instance requests` in us-west-2 needs 4 vcpu for a `g6.xlarge` (8 in this account).
2. pick a subnet with a route out. the default subnets in us-west-2 work.
3. launch. this runs the script, which reads the current deep learning ami from ssm, then starts a spot request:

   ```bash
   provision/launch.sh aerospaceug-admin us-west-2 <subnet-id> bryanchasko-blender-worker g6.xlarge blender-on-aws-gpu
   ```

   on `InsufficientInstanceCapacity`, try the next subnet, or wait. this session waited 75 minutes across four zones
   for a `g5.xlarge` on 2026-12-14. a `g6.xlarge` came up in one zone on the third try on 2026-12-15.
4. wait for ready. the instance installs blender 5.2 lts, renders a gpu probe, then writes `READY`:

   ```bash
   bin/blender-ec2 up && bin/blender-ec2 status
   ```

   the rebuild on 2026-12-15 went from launch to `READY blender=5.2.5 probe_seconds=9 gpu_peak_mib=1240` in about 3 minutes.
5. prove the path. one optix job, as the gpu probe in [gpu-rendering.md](gpu-rendering.md) describes:

   ```bash
   bin/blender-ec2 run check 'nvidia-smi -L; blender --version | head -1'
   ```

   the rebuild printed `GPU 0: NVIDIA L4`, `Blender 5.2.5 LTS`, then `exit 0`.

the rebuilt instance is a new instance id. update `BLENDER_EC2_INSTANCE_ID` everywhere the old one was set.

## remove the instance

stop, to keep the disk for the next run:

```bash
bin/blender-ec2 down
```

terminate, to remove the disk too. cancel the spot request first, or the request starts a new instance:

```bash
SIR=$(aws ec2 describe-instances --instance-ids <instance-id> --query 'Reservations[0].Instances[0].SpotInstanceRequestId' \
  --output text --profile aerospaceug-admin --region us-west-2)
aws ec2 cancel-spot-instance-requests --spot-instance-request-ids "$SIR" --profile aerospaceug-admin --region us-west-2
aws ec2 terminate-instances --instance-ids <instance-id> --profile aerospaceug-admin --region us-west-2
```

after a terminate, rebuild from nothing above. the repo keeps every step.

## what the rebuild does not cover

- the job files in s3. they hold inputs, outputs, not state. remove them after each job.
- an ami for a faster rebuild: none exists. one would cost about the same as the disk.
- the cpu instances. those launch with `MARKET=ondemand`, using the plain amazon linux image. see [cpu-instances.md](cpu-instances.md).
