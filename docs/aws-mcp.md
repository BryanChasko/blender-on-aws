# drive the instance from an agent with the aws mcp server

the [aws mcp server](https://docs.aws.amazon.com/agent-toolkit/latest/userguide/getting-started-aws-mcp-server.html)
is a managed remote mcp server. the server gives a coding agent aws documentation search, skills, `aws___run_script`,
which runs python with boto3 in a sandbox under the caller's own credentials. those tools start the instance, send the instance a
render, stop the instance, with no wrapper script on the agent's side.

## connect the server

endpoints: `https://aws-mcp.us-east-1.api.aws/mcp`, `https://aws-mcp.us-west-2.api.aws/mcp`, plus six more regions.
the endpoint picks the server. `AWS_REGION` picks the default region for the server's aws calls.

sigv4 through the mcp proxy for aws. use this option when the agent runs in a terminal or ide, or switches accounts.
kiro reads the entry from `~/.kiro/settings/mcp.json`:

```json
{
  "mcpServers": {
    "aws-mcp": {
      "command": "uvx",
      "timeout": 100000,
      "transport": "stdio",
      "args": [
        "mcp-proxy-for-aws-cli@latest",
        "https://aws-mcp.us-east-1.api.aws/mcp",
        "--profile", "my-blender-profile",
        "--metadata", "AWS_REGION=us-west-2"
      ]
    }
  }
}
```

oauth, no local proxy. kiro cli 2.11 or later:

```bash
kiro-cli mcp add --name aws-mcp --url https://aws-mcp.us-east-1.api.aws/mcp
```

the role that signs in needs the managed policy `AWSMCPSignInOAuthAccessPolicy`. remove any older
`aws-api-mcp-server` or `aws-knowledge-mcp-server` entries first. the aws docs warn that the overlapping tools
confuse the agent.

## the tools this repo uses

| tool                               | use here                                                                     |
| ---------------------------------- | ---------------------------------------------------------------------------- |
| `aws___run_script`                 | start, run, stop: the script below                                           |
| `aws___get_tasks`                  | poll a long `run_script` that came back as a task id with a working status   |
| `aws___get_presigned_url`          | an amazon s3 upload or download url for a job tarball, when the agent has no amazon s3 cli |
| `aws___get_regional_availability`  | check that `g5.2xlarge` is offered in a region before provisioning there    |
| `aws___search_documentation`       | look up a limit or an error code mid-session                                 |

## the run script

ask the agent in plain words. for example: "with aws___run_script, start instance <id> in us-west-2, wait for aws systems manager,
run `nvidia-smi -L`, `$BLENDER --version` on the instance, print the output, then stop the instance". the script the agent sends is
the same boto3 loop as [`examples/aws-api/instance.py`](../examples/aws-api/instance.py):

```python
import time
import boto3

instance = "<instance-id>"
ec2 = boto3.client("ec2", region_name="us-west-2")
ssm = boto3.client("ssm", region_name="us-west-2")

ec2.start_instances(InstanceIds=[instance])
ec2.get_waiter("instance_running").wait(InstanceIds=[instance])
while not ssm.describe_instance_information(
    Filters=[{"Key": "InstanceIds", "Values": [instance]}]
)["InstanceInformationList"]:
    time.sleep(5)

cid = ssm.send_command(
    InstanceIds=[instance],
    DocumentName="AWS-RunShellScript",
    Parameters={"commands": ["nvidia-smi -L", "/usr/local/bin/blender --version | head -1"]},
)["Command"]["CommandId"]
while True:
    time.sleep(3)
    try:
        inv = ssm.get_command_invocation(CommandId=cid, InstanceId=instance)
    except ssm.exceptions.InvocationDoesNotExist:
        continue
    if inv["Status"] not in ("Pending", "InProgress", "Delayed"):
        break
print(inv["Status"], inv["StandardOutputContent"])

ec2.stop_instances(InstanceIds=[instance])
```

a start takes a minute or two, so the call may come back as a task. the agent then polls the task with
`aws___get_tasks`.

## keep the permissions narrow

`aws___run_script` acts with whatever the signing role can do. point the profile at a role that holds only the
driver policy in [`iam/driver-policy.json`](../iam/driver-policy.json). that policy allows start, stop, send-command on
instances tagged `gpu-pool=true`, describe calls, get, put on one amazon s3 prefix. the agent can then render all day but
cannot launch, resize, or terminate anything. the aws security blog post
[understanding iam for managed aws mcp servers](https://aws.amazon.com/blogs/security/understanding-iam-for-managed-aws-mcp-servers/)
covers the condition keys that narrow the access further.

the script above was run here with plain boto3 (`instance.py`), not through the hosted sandbox. the sandbox runs the same
boto3 calls under the same role.
