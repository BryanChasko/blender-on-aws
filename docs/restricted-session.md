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
