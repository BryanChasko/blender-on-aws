# provision the gpu box

one time, with an admin role. after this, the box is started, used and stopped with three narrow permissions.

## what you need first

| item               | value                                                                                                                                  |
| ------------------ | -------------------------------------------------------------------------------------------------------------------------------------- |
| spot vcpu quota    | "all g and vt spot instance requests" at least 8 (one `g5.2xlarge`), or 4 for a `g5.xlarge`. check: `aws service-quotas get-service-quota --service-code ec2 --quota-code L-3819A6DF` |
| subnet             | one with a route out. a default subnet with public ips works. first boot downloads blender (about 400 mb) and the dnf packages        |
| instance profile   | a role with `AmazonSSMManagedInstanceCore` plus get and put on one s3 prefix. see [../iam/box-role.json](../iam/box-role.json)         |
| bucket             | any bucket both the box role and your driver role can read and write under one prefix                                                  |

no key pair, no security group ingress rule. the default security group is fine, because ssm and s3 traffic is
outbound only.

## pick the size

| type          | ram   | gpu            | use it for                                                                                           |
| ------------- | ----- | -------------- | ---------------------------------------------------------------------------------------------------- |
| `g5.xlarge`   | 16 gb | a10g, 24 gb    | game-ready rigs, glb clips, sumerian hosts, thumbnails. 4 vcpu                                       |
| `g5.2xlarge`  | 32 gb | a10g, 24 gb    | production character files, anything with render-time subdivision, comfyui with sdxl. 8 vcpu         |

pick `g5.2xlarge` when in doubt. the picchu `mayu_rig_render.blend` from the nimble studio demo assets peaked at
21.9 gb of system ram during an eevee turntable. on a `g5.xlarge` the kernel killed blender (exit 137), and a
second try with subdivision capped at 1 thrashed until ssm timed out after 28 minutes. a spot instance cannot change
type, not even when stopped (`UnsupportedOperation`), so the wrong size means a new box.

## launch

```bash
git clone https://github.com/BryanChasko/blender-on-aws && cd blender-on-aws
provision/launch.sh <admin-profile> us-west-2 <subnet-id> <instance-profile-name> g5.2xlarge blender-box
```

the script:

- reads the current aws deep learning base oss nvidia driver ami for amazon linux 2023 from the public ssm
  parameter `/aws/service/deeplearning/ami/x86_64/base-oss-nvidia-driver-gpu-amazon-linux-2023/latest/ami-id`.
  the nvidia driver is already installed, so there is no driver step.
- requests a persistent spot instance that stops on interruption, so its disk survives.
- sets a 100 gb gp3 root and imdsv2 only.
- passes [`provision/user-data.sh`](../provision/user-data.sh), which installs blender 5.2 lts, the x11 and gl
  libraries blender links against, and the vulkan loader, then renders one probe frame on the gpu.
- tags the instance `Project=blender-on-aws` and `gpu-pool=true`. the second tag is what a restricted driver
  role is allowed to start, stop and send commands to.

## check it

```bash
export BOX_ID=<instance-id> BOX_BUCKET=<bucket> BOX_PROFILE=<profile> BOX_REGION=us-west-2
bin/blender-box up
bin/blender-box status
```

pass looks like this (measured on the test box, 2026-12-13):

```text
state: running
READY blender=5.2.5 probe_seconds=9 gpu_peak_mib=1258
NVIDIA A10G, 0 %, 0 MiB
```

first boot to `READY` took about 2.5 minutes. `PROBE_FAILED` means blender rendered without touching the gpu: read
[vulkan-headless.md](vulkan-headless.md).

## cost while idle

a stopped box costs only its disk: 100 gb of gp3 is about $8 a month in us-west-2. a running `g5.2xlarge` spot
read $0.55 to $0.84 an hour across us-west-2 zones on 2026-12-13. spot prices move, so check before you launch:

```bash
aws ec2 describe-spot-price-history --instance-types g5.xlarge g5.2xlarge g6.xlarge \
  --product-descriptions Linux/UNIX --start-time "$(date -u +%FT%TZ)" --region us-west-2
```

## remove it

a persistent spot instance relaunches itself after a terminate unless its request is cancelled first:

```bash
SIR=$(aws ec2 describe-instances --instance-ids <id> --query 'Reservations[0].Instances[0].SpotInstanceRequestId' --output text)
aws ec2 cancel-spot-instance-requests --spot-instance-request-ids "$SIR"
aws ec2 terminate-instances --instance-ids <id>
```
