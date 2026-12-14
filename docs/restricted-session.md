# drive the instance from a restricted session

a launch needs `ec2:RunInstances`, `iam:PassRole`, a dozen describe calls. a day of rendering needs three
things: start the instance, send the instance commands, stop the instance. with the two sets of permissions split, a
session without full trust (a browser sandbox, an ai coding agent, a shared ci-like runner) can render all day. the
session cannot create a machine.

## the split

| who                   | does                                                         | permissions                                                                          |
| --------------------- | ------------------------------------------------------------ | ------------------------------------------------------------------------------------ |
| an admin, once        | `provision/launch.sh`, tags the instance `gpu-pool=true`          | full ec2 permissions. `iam:PassRole` for the instance role                           |
| the restricted session | `bin/blender-ec2 up, put, run, get, down`                    | [../iam/driver-policy.json](../iam/driver-policy.json): start, stop, send-command, each scoped to that tag. get, put on one s3 prefix |
| the instance                | pulls inputs, pushes outputs, answers ssm                    | `AmazonSSMManagedInstanceCore`, plus [../iam/instance-role.json](../iam/instance-role.json)     |

two conditions scope the permissions:

- `ec2:ResourceTag/gpu-pool = true` on `ec2:StartInstances`, `ec2:StopInstances`
- `ssm:resourceTag/gpu-pool = true` on `ssm:SendCommand` for the instance resource, with the
  `AWS-RunShellScript` document allowed as a separate resource

the session can then run any shell command on that instance, as root. treat the instance as part of the session's trust
boundary. give the instance role nothing beyond the one s3 prefix.

## what the session cannot do, with the workaround

| the session cannot                                 | so                                                                                                   |
| ------------------------------------------ | ---------------------------------------------------------------------------------------------------- |
| launch, resize or terminate                | ask the admin. a spot instance cannot change type anyway, so a resize is a new instance                    |
| restart an instance whose spot request was cancelled | same. `up` reports the state, then stops                                                           |
| start an instance when spot has no capacity      | `up` returns `InsufficientInstanceCapacity`. retry every few minutes. see [spot.md](spot.md) |
| open a shell (`ssm start-session`)         | not needed. every command goes through `run`. cloudtrail records each `run`                    |
| list or delete in the bucket               | not needed. one tarball per direction, fixed keys                                                    |

## a sandbox role the operator does not control

some sandboxes hand the operator a role with a fixed tag condition, plus a fixed s3 prefix. fit the instance to the
role, not the other way round:

1. tag the instance with whatever tag the role's `ec2:ResourceTag` condition names.
2. set `BLENDER_EC2_PREFIX` to a prefix that the role, plus the instance role, can get, put. a pattern such as
   `run-*/samples/*` works with `BLENDER_EC2_PREFIX=run-blender/samples`, because the tarball keys become
   `run-blender/samples/<job>/in.tar.gz`, `out.tar.gz`.
3. set `BLENDER_EC2_BUCKET_REGION` when the bucket lives in another region than the instance. cross-account works when the
   bucket policy names the instance role.
4. set `BLENDER_EC2_S3_PROFILE` when the session reaches the bucket through a different role than the one that drives
   the instance. `ec2` calls, `ssm` calls use `BLENDER_EC2_PROFILE`. `s3` calls use `BLENDER_EC2_S3_PROFILE`.
5. a role that may launch but not read ssm parameters or cancel spot requests: pass `AMI=<ami-id>`, plus the tag
   value the role's `RunInstances` condition requires as `PROJECT=<value>`, to `provision/launch.sh`. stop the instance
   at the end of the session. never terminate the instance. a terminated persistent spot instance is replaced unless the
   spot request is cancelled. the role cannot cancel the request. a user stop disables the request instead.

## check a sandbox role before the first launch

the iam policy simulator answers each permission question without launching anything. pass the context keys the
role's conditions read (region, instance type, request tag, instance profile), or every answer comes back
`implicitDeny`:

```bash
aws iam simulate-principal-policy --profile <admin-profile> --region us-west-2 \
  --policy-source-arn arn:aws:iam::<account>:role/<sandbox-role> \
  --action-names ec2:RunInstances --resource-arns 'arn:aws:ec2:us-west-2:<account>:instance/x' \
  --context-entries ContextKeyName=aws:RequestedRegion,ContextKeyValues=us-west-2,ContextKeyType=string \
    ContextKeyName=ec2:InstanceType,ContextKeyValues=g6.xlarge,ContextKeyType=string \
    ContextKeyName=aws:RequestTag/Project,ContextKeyValues=<project-tag>,ContextKeyType=string \
    ContextKeyName=ec2:InstanceProfile,ContextKeyValues=arn:aws:iam::<account>:instance-profile/<instance-profile>,ContextKeyType=string \
  --query 'EvaluationResults[].[EvalActionName,EvalDecision]' --output text
```

verified 2026-12-14 by `aws iam simulate-principal-policy` against two browser sandbox roles: one that launches, one
that only drives tagged instances.

| call | launching role | driving role |
| --- | --- | --- |
| `ec2:RunInstances`, `g5.*` or `g6.*`, required tag, required instance profile | allowed | denied |
| `ec2:RunInstances`, `t3.micro`, `c7a.2xlarge` | denied: the role lists gpu types only | denied |
| `ec2:RunInstances` with another `Project` tag value | denied | denied |
| `ec2:StartInstances`, `StopInstances`, `ssm:SendCommand` on a tagged instance | allowed | allowed |
| the same calls on an instance with another tag | denied | denied |
| `ec2:DescribeInstances`, `ssm:DescribeInstanceInformation`, `ssm:GetCommandInvocation` | allowed | allowed |
| `ssm:GetParameter` (the ami lookup in `launch.sh`) | denied: pass `AMI=<ami-id>` | denied |
| `ec2:CancelSpotInstanceRequests` | denied: stop, never terminate | denied |
| `s3:GetObject`, `s3:PutObject` on the job prefix | denied: set `BLENDER_EC2_S3_PROFILE` to the driving role | allowed |

the pair covers the whole loop: the launching role runs `provision/launch.sh` with `AMI`, `PROJECT` set, then
`bin/blender-ec2 up, run, down`. the driving role moves the tarballs. a cpu instance for small jobs needs the
cpu type in the launching role's `ec2:InstanceType` list first.

## the loop from a browser sandbox, end to end

verified 2026-12-14 by these commands, typed into a live browser sandbox session (a headless browser drove the page),
with the launching role as `jitsi-video-hosting`, the driving role as `aerospaceug-admin`. one `t3.small` on-demand
stood in for the gpu instance: the permission path is the same, the cost is a few cents. on-demand, because the
launching role cannot cancel a spot request.

```bash
git clone --depth 1 https://github.com/BryanChasko/blender-on-aws boa && cd boa
P="--profile jitsi-video-hosting --region us-west-2"
AMI=$(aws ec2 describe-images --owners amazon --filters 'Name=name,Values=al2023-ami-2023.*-kernel-6.*-x86_64' \
  --query 'sort_by(Images,&CreationDate)[-1].ImageId' --output text $P)
SUB=$(aws ec2 describe-subnets --filters Name=default-for-az,Values=true Name=availability-zone,Values=us-west-2a \
  --query 'Subnets[0].SubnetId' --output text $P)
ID=$(MARKET=ondemand PROJECT=<project-tag> AMI=$AMI provision/launch.sh jitsi-video-hosting us-west-2 $SUB \
  <instance-profile> t3.small blender-on-aws-bench-test | tail -1)
export BLENDER_EC2_INSTANCE_ID=$ID BLENDER_EC2_PROFILE=jitsi-video-hosting BLENDER_EC2_REGION=us-west-2 \
  BLENDER_EC2_BUCKET=<bucket> BLENDER_EC2_BUCKET_REGION=us-east-1 BLENDER_EC2_S3_PROFILE=aerospaceug-admin \
  BLENDER_EC2_PREFIX=run-blender/samples
bin/blender-ec2 up
mkdir -p ~/job && echo hello from bench > ~/job/hello.txt && bin/blender-ec2 put benchtest ~/job
bin/blender-ec2 run benchtest 'cat in/hello.txt; uname -m; nproc; echo done > out/result.txt' 300
bin/blender-ec2 get benchtest ~/res && cat ~/res/result.txt
bin/blender-ec2 status
bin/blender-ec2 down
aws ec2 wait instance-stopped --instance-ids $ID $P
aws ec2 terminate-instances --instance-ids $ID $P
```

| step | seconds | result |
| --- | --- | --- |
| clone, ami, subnet lookups | 23 | `ssm:GetParameter` is denied, so the ami comes from `describe-images` |
| launch | 9 | instance id printed |
| `up` | 17 | `up: <instance-id> online` |
| `put` | 8 | one tarball under `run-blender/samples/benchtest/` |
| `run` | 13 | `hello from bench`, `x86_64`, `2`, `exit 0` |
| `get` | 3 | `done` |
| `status`, after first boot | 74 | `READY cpu blender=5.2.5 probe_seconds=5 cores=2` |
| `down`, wait for stopped | 22 | `stopping` |
| terminate | 9 | `terminated`. nothing is left: an on-demand instance has no request to relaunch the instance |

the driving role has no s3 delete. an admin removes the two job tarballs afterwards.

<img src="assets/bench-session-run.webp" width="100%" alt="the bench terminal after up, put, run, get, status: every step exits 0, the cpu instance reports READY">

<sub>bucket name, instance id blanked in the screenshot.</sub>
