# provision the gpu instance

one time, with an admin role. after that, the instance is started, used, stopped with three narrow permissions.

## prerequisites

| item               | value                                                                                                                                  |
| ------------------ | -------------------------------------------------------------------------------------------------------------------------------------- |
| spot vcpu quota    | `all g and vt spot instance requests` at least 8 (one `g5.2xlarge`), or 4 for a `g5.xlarge`. check: `aws service-quotas get-service-quota --service-code ec2 --quota-code L-3819A6DF` |
| subnet             | one with a route out. a default subnet with public ips works. first boot downloads blender (about 400 mb) plus the dnf packages        |
| instance profile   | a role with `AmazonSSMManagedInstanceCore`, plus get, put permissions on one s3 prefix. see [../iam/instance-role.json](../iam/instance-role.json)         |
| bucket             | any bucket where the instance role, plus the driver role, has read, write access under one prefix                                      |

no key pair. no security group ingress rule. the default security group is fine, because ssm, s3 traffic is
outbound only.

## pick the size

| type          | ram   | gpu            | use for                                                                                              |
| ------------- | ----- | -------------- | ---------------------------------------------------------------------------------------------------- |
| `g5.xlarge`   | 16 gb | a10g, 24 gb    | game-ready rigs, glb clips, sumerian hosts, thumbnails. 4 vcpu                                       |
| `g5.2xlarge`  | 32 gb | a10g, 24 gb    | production character files, anything with render-time subdivision, comfyui with sdxl. 8 vcpu         |

pick `g5.2xlarge` when in doubt. the picchu `mayu_rig_render.blend` from the nimble studio demo assets peaks at
21.9 gb of system ram during an eevee render. on a `g5.xlarge`, the kernel kills blender (exit 137). with subdivision
capped at 1, the render thrashes until ssm times out. a spot instance cannot change type, not even when stopped
(`UnsupportedOperation`), so the wrong size means a new instance.

## launch

```bash
git clone https://github.com/BryanChasko/blender-on-aws && cd blender-on-aws
provision/launch.sh <admin-profile> us-west-2 <subnet-id> <instance-profile-name> g5.2xlarge blender-ec2
```

the script:

- reads the current aws deep learning base oss nvidia driver ami for amazon linux 2023 from the public ssm
  parameter `/aws/service/deeplearning/ami/x86_64/base-oss-nvidia-driver-gpu-amazon-linux-2023/latest/ami-id`.
  the nvidia driver is already installed, so there is no driver step.
- requests a persistent spot instance that stops on interruption, so the disk survives.
- sets a 100 gb gp3 root, with imdsv2 only.
- passes [`provision/user-data.sh`](../provision/user-data.sh). that script installs blender 5.2 lts, the x11 plus gl
  libraries blender links against, the vulkan loader. that script then renders one probe frame on the gpu.
- tags the instance with `Project=blender-on-aws`, plus `gpu-pool=true`. the second tag is what a restricted driver
  role is allowed to start, stop, send commands to.

## check the instance

```bash
export BLENDER_EC2_INSTANCE_ID=<instance-id> BLENDER_EC2_BUCKET=<bucket> BLENDER_EC2_PROFILE=<profile> BLENDER_EC2_REGION=us-west-2
bin/blender-ec2 up
bin/blender-ec2 status
```

pass looks like this (measured on the test instance, 2026-12-13):

```text
state: running
READY blender=5.2.5 probe_seconds=9 gpu_peak_mib=1258
NVIDIA A10G, 0 %, 0 MiB
```

first boot to `READY` takes about 2.5 minutes. `PROBE_FAILED` means blender rendered without touching the gpu. read
[gpu-rendering.md](gpu-rendering.md).

## cost while idle

a stopped instance costs only the disk: 100 gb of gp3 is about $8 a month in us-west-2. a running `g5.2xlarge` spot
read $0.55 to $0.84 an hour across us-west-2 zones on 2026-12-13. spot prices move, so check before launching:

```bash
aws ec2 describe-spot-price-history --instance-types g5.xlarge g5.2xlarge g6.xlarge \
  --product-descriptions Linux/UNIX --start-time "$(date -u +%FT%TZ)" --region us-west-2
```

## remove the instance

a persistent spot instance relaunches after a terminate unless the spot request is cancelled first:

```bash
SIR=$(aws ec2 describe-instances --instance-ids <id> --query 'Reservations[0].Instances[0].SpotInstanceRequestId' --output text)
aws ec2 cancel-spot-instance-requests --spot-instance-request-ids "$SIR"
aws ec2 terminate-instances --instance-ids <id>
```
