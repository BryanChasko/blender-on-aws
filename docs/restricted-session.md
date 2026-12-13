# drive the box from a restricted session

a launch needs `ec2:RunInstances`, `iam:PassRole` and a dozen describe calls. a day of rendering needs three
things: start the box, send it commands, stop it. split the two, and a session you do not fully trust (a browser
sandbox, an ai coding agent, a shared ci-like runner) can render all day without ever being able to create a
machine.

## the split

| who                   | does                                                         | permissions                                                                          |
| --------------------- | ------------------------------------------------------------ | ------------------------------------------------------------------------------------ |
| an admin, once        | `provision/launch.sh`, tags the box `gpu-pool=true`          | full ec2 and `iam:PassRole` for the box role                                         |
| the restricted session | `bin/blender-box up, put, run, get, down`                    | [../iam/driver-policy.json](../iam/driver-policy.json): start, stop and send-command scoped to that tag, get and put on one s3 prefix |
| the box                | pulls inputs, pushes outputs, answers ssm                    | `AmazonSSMManagedInstanceCore` plus [../iam/box-role.json](../iam/box-role.json)     |

two conditions do the scoping:

- `ec2:ResourceTag/gpu-pool = true` on `ec2:StartInstances` and `ec2:StopInstances`
- `ssm:resourceTag/gpu-pool = true` on `ssm:SendCommand` for the instance resource, with the
  `AWS-RunShellScript` document allowed as its own resource

the session can then run any shell command on that box, as root. treat the box as part of the session's trust
boundary: give the box role nothing beyond its one s3 prefix.

## what the session cannot do, and what to do instead

| it cannot                                  | so                                                                                                   |
| ------------------------------------------ | ---------------------------------------------------------------------------------------------------- |
| launch, resize or terminate                | ask the admin. a spot instance cannot change type anyway, so a resize is a new box                    |
| restart a box whose spot request was cancelled | same. `up` reports the state and stops                                                           |
| start a box when spot has no capacity      | `up` returns `InsufficientInstanceCapacity`. retry every few minutes: capacity in one earlier project came back 3 minutes after a full miss |
| open a shell (`ssm start-session`)         | not needed. every command goes through `run`, which also records it in cloudtrail                    |
| list or delete in the bucket               | not needed. one tarball per direction, fixed keys                                                    |

## a sandbox whose role you do not control

some sandboxes hand you a role with a fixed tag condition and a fixed s3 prefix. fit the box to the role instead of
the other way round:

1. tag the box with whatever tag the role's `ec2:ResourceTag` condition names.
2. set `BOX_PREFIX` to a prefix the role and the box role can both get and put. a pattern such as
   `run-*/samples/*` works with `BOX_PREFIX=run-blender/samples`, because the tarball keys become
   `run-blender/samples/<job>/in.tar.gz` and `out.tar.gz`.
3. set `BOX_BUCKET_REGION` when the bucket lives in another region than the box. cross-account works when the
   bucket policy names the box role.
4. set `BOX_S3_PROFILE` when the session reaches the bucket through a different role than the one that drives
   the box. `ec2` and `ssm` calls use `BOX_PROFILE`, `s3` calls use `BOX_S3_PROFILE`.
5. a role that may launch but not read ssm parameters or cancel spot requests: pass `AMI=<ami-id>` and the tag
   value its `RunInstances` condition requires as `PROJECT=<value>` to `provision/launch.sh`. stop the box when you
   are done, never terminate it: a terminated persistent spot instance is replaced unless its request is cancelled,
   and the role cannot cancel it. a user stop disables the request instead.
