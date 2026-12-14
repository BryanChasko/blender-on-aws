# drive the box with the aws api

`bin/blender-box` is bash around the aws cli. the same loop is five api calls, so it ports to any sdk. the
python version is [`examples/aws-api/box.py`](../examples/aws-api/box.py), tested against the g5 box on
2026-12-13: `status` printed `state=running type=g5.2xlarge market=on-demand ssm=True`, and
`run 'nvidia-smi -L'` printed `GPU 0: NVIDIA A10G` and exited 0.

| step         | api call                                              | iam action                                  |
| ------------ | ----------------------------------------------------- | ------------------------------------------- |
| start        | `ec2:StartInstances`, then the `instance_running` waiter | `ec2:StartInstances`, `ec2:DescribeInstances` |
| wait for ssm | `ssm:DescribeInstanceInformation` until `PingStatus` is `Online` | `ssm:DescribeInstanceInformation` |
| run          | `ssm:SendCommand` with `AWS-RunShellScript`, then poll `ssm:GetCommandInvocation` | `ssm:SendCommand`, `ssm:GetCommandInvocation` |
| move files   | `s3:PutObject` and `s3:GetObject` on one prefix       | the same two                                |
| stop         | `ec2:StopInstances`                                   | `ec2:StopInstances`                         |

the narrow driver policy that allows exactly these is [`iam/driver-policy.json`](../iam/driver-policy.json).

## aws cli

```bash
P="--profile my-profile --region us-west-2"
aws ec2 start-instances --instance-ids "$BOX_ID" $P
aws ec2 wait instance-running --instance-ids "$BOX_ID" $P

cid=$(aws ssm send-command --instance-ids "$BOX_ID" --document-name AWS-RunShellScript \
  --parameters 'commands=["nvidia-smi -L"]' --query Command.CommandId --output text $P)
aws ssm wait command-executed --command-id "$cid" --instance-id "$BOX_ID" $P
aws ssm get-command-invocation --command-id "$cid" --instance-id "$BOX_ID" \
  --query StandardOutputContent --output text $P

aws ec2 stop-instances --instance-ids "$BOX_ID" $P
```

`aws ssm wait command-executed` gives up after 100 seconds. a render runs longer, so `bin/blender-box` polls
`get-command-invocation` itself.

## boto3

the core of `box.py`, one shell command on the box:

```python
import time
import boto3

ssm = boto3.Session(profile_name="my-profile", region_name="us-west-2").client("ssm")
cid = ssm.send_command(
    InstanceIds=[box_id],
    DocumentName="AWS-RunShellScript",
    Parameters={"commands": ["cd /root && $BLENDER -P render.py"], "executionTimeout": ["3600"]},
)["Command"]["CommandId"]
while True:
    time.sleep(3)
    try:
        inv = ssm.get_command_invocation(CommandId=cid, InstanceId=box_id)
    except ssm.exceptions.InvocationDoesNotExist:  # the invocation shows up a moment after send_command
        continue
    if inv["Status"] not in ("Pending", "InProgress", "Delayed"):
        break
print(inv["Status"], inv["StandardOutputContent"])
```

```bash
export BOX_ID=<instance-id> BOX_PROFILE=<profile> BOX_REGION=us-west-2
python3 examples/aws-api/box.py up
python3 examples/aws-api/box.py run 'nvidia-smi --query-gpu=name,memory.used --format=csv'
python3 examples/aws-api/box.py down
```

## things the api will do to you

- `get_command_invocation` raises `InvocationDoesNotExist` for a second or two after `send_command`. retry it.
- ssm keeps only the first 24,000 characters of stdout in the response. grep blender's output on the box
  (`2>&1 | grep -E "POSE_|Traceback|rror:"`) or write a log to `out/` and pull it with the tarball.
- `executionTimeout` is a string inside a list. the default is 3600 seconds. a render longer than that is killed.
- the ssm agent comes online some seconds after the instance reaches `running`. wait for `Online` before the
  first `send_command`, or it fails with `InvalidInstanceId`.
