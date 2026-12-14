# infrastructure as code

the aws cloudformation and aws cdk samples provision the same blender gpu box that
[provision/launch.sh](../provision/launch.sh) creates. the aws sam sample adds an idle stopper to a box that already
exists. use them when a box should live in a stack you can review, diff and delete as a unit. the launch script stays the
quick path for a one-off box.

| sample | path | what it creates |
| --- | --- | --- |
| aws cloudformation | [infra/cloudformation/blender-box.yaml](../infra/cloudformation/blender-box.yaml) | box role and profile, launch template, one instance, driver policy |
| aws cdk (typescript) | [infra/cdk](../infra/cdk) | the same resources, from `lib/blender-box-stack.ts` |
| aws sam | [infra/sam](../infra/sam) | a scheduled lambda, `stop-idle-box`, that stops an existing box when it sits idle |

every command below uses `<profile>`, `<region>`, `<stack-name>`, `<bucket>`, `<subnet-id>` and `<instance-id>`
placeholders. replace them with your values. the bucket must exist and the box role and your driver role must both
reach it under `blender-box/`. see [provision-gpu-box.md](provision-gpu-box.md) for what the subnet needs.

## validate

`make iac` runs every validator below. `make check` runs `make iac` too.

```bash
cfn-lint infra/cloudformation/*.yaml
cd infra/sam && sam validate --lint && sam build && cd ../..
python3 -m pytest -q -p no:cacheprovider infra/sam/functions
cd infra/cdk && npm ci && npx cdk synth && cd ../..
```

the cdk synth needs no credentials when the stack is environment-agnostic, which it is.

## aws cloudformation

one stack, one command. the image id is read from the public ssm parameter when the stack is created.

```bash
aws cloudformation deploy --profile <profile> --region <region> --stack-name <stack-name> \
  --template-file infra/cloudformation/blender-box.yaml --capabilities CAPABILITY_IAM \
  --parameter-overrides BucketName=<bucket> SubnetId=<subnet-id> MarketType=spot

aws cloudformation describe-stacks --profile <profile> --region <region> --stack-name <stack-name> \
  --query 'Stacks[0].Outputs'
```

the outputs are `InstanceId`, `InstanceProfileName` and `DriverPolicyArn`. put `InstanceId` in `BOX_ID`
for [bin/blender-box](../bin/blender-box).

## aws cdk

cdk needs a bootstrapped account and region once. the stack has the same parameters as the cloudformation sample.

```bash
cd infra/cdk && npm ci
npx cdk bootstrap --profile <profile> --region <region>
npx cdk deploy BlenderBoxStack --profile <profile> --region <region> \
  --parameters BlenderBoxStack:BucketName=<bucket> --parameters BlenderBoxStack:SubnetId=<subnet-id> \
  --parameters BlenderBoxStack:MarketType=spot --require-approval broadening
```

`npx cdk synth` writes `cdk.out/`. the user data is read from [provision/user-data.sh](../provision/user-data.sh)
when the app runs, so editing that file changes the next synth.

## aws sam

sam adds a lambda to a box that already exists. the box comes from one of the other two samples or from
`provision/launch.sh`. the function runs every 15 minutes.

```bash
cd infra/sam && sam build
sam deploy --profile <profile> --region <region> --stack-name <stack-name> --resolve-s3 \
  --capabilities CAPABILITY_IAM --parameter-overrides InstanceId=<instance-id>
```

each run does this:

1. reads the instance state. a box that is not running is left alone.
2. sends one shell command over ssm send-command: `pgrep -f "[b]lender -b"` and `nvidia-smi` gpu utilization.
3. stops the box only when no blender process runs and the gpu reads 0 percent. a failed command, a missing
   `nvidia-smi` (a cpu box) or any other unclear answer keeps the box running.

the pattern is `[b]lender -b`, not `blender -b`. the shell that ssm starts carries the command text, so a plain
pattern would match that shell and the box would never look idle.

the decision logic has unit tests in [infra/sam/functions/stop-idle-box/test_app.py](../infra/sam/functions/stop-idle-box/test_app.py).
they stub boto3 and make no aws calls.

## parameters

| parameter | cloudformation | cdk | sam | default | meaning |
| --- | --- | --- | --- | --- | --- |
| box name | `BoxName` | `BoxName` | n/a | `blender-box` | value of the `Name` tag on the instance and its volume |
| project tag | `ProjectTag` | `ProjectTag` | n/a | `blender-on-aws` | value of the `Project` tag |
| bucket | `BucketName` | `BucketName` | n/a | none | bucket for the job tarballs under `blender-box/` |
| subnet | `SubnetId` | `SubnetId` | n/a | none | subnet with a route out |
| instance type | `InstanceType` | `InstanceType` | n/a | `g5.2xlarge` | `g5.xlarge` or `g5.2xlarge` |
| market | `MarketType` | `MarketType` | n/a | `spot` | `spot` (persistent, stop on interruption) or `ondemand` |
| image | `ImageId` | none, resolved in code | n/a | deep learning base oss nvidia driver ami, from ssm | ssm parameter read at deploy time |
| instance | n/a | n/a | `InstanceId` | none | the existing box the function checks and stops |

the cdk stack names its image parameter after the ssm path, because `ec2.MachineImage.fromSsmParameter` creates it.
the cloudformation sample exposes the same path as `ImageId`.

## how it maps to launch.sh

| launch.sh | sample |
| --- | --- |
| `AMI_PARAM` (default: deep learning base oss nvidia driver ami) | `ImageId` (cloudformation), `MachineImage.fromSsmParameter` (cdk) |
| `<instance-profile-name>` argument, an existing profile | the sample creates `BoxRole` and `BoxInstanceProfile` |
| `<subnet-id>` argument | `SubnetId` |
| `[instance-type]` argument (default `g5.xlarge`) | `InstanceType` (default `g5.2xlarge`, as in the docs) |
| `[name]` argument (default `blender-box`) | `BoxName` |
| `PROJECT` env (default `blender-on-aws`) | `ProjectTag` |
| `MARKET=spot` or `ondemand` | `MarketType` |
| `--instance-market-options` persistent spot, stop on interruption | launch template `InstanceMarketOptions`, set when `MarketType` is `spot` |
| `--block-device-mappings` `/dev/xvda`, 100 gb gp3, delete on termination | launch template `BlockDeviceMappings` |
| `--metadata-options` imdsv2 required | launch template `MetadataOptions` |
| `--user-data file://provision/user-data.sh` | launch template `UserData`: the file contents, inline (cloudformation) or read at synth (cdk) |
| instance tags `Name`, `Project`, `gpu-pool=true` | `AWS::EC2::Instance` tags |
| volume tags `Name`, `Project` | launch template `TagSpecifications` |
| no key pair, no inbound rule | none created. the instance uses the default security group |
| driver access | `DriverPolicyArn` output, the policy from [iam/driver-policy.json](../iam/driver-policy.json) |

## before you deploy

- stack delete terminates the box. a persistent spot request relaunches a terminated instance unless its request is
  cancelled first. see the remove section in [provision-gpu-box.md](provision-gpu-box.md).
- the spot option lives in the launch template and the sample uses `AWS::EC2::Instance`. no check in this repo
  confirms that a stack-launched instance comes up as a spot instance. check the instance lifecycle after the first
  deploy.
- the spot quota is `all g and vt spot instance requests`. check it first (see provision-gpu-box.md).
- `make check` skips `infra/*/node_modules` in its docs scan, and `make iac` removes `node_modules`, `cdk.out` and
  `.aws-sam` when it finishes.
