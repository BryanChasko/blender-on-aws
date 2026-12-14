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
run `nvidia-smi -L`, `$BLENDER --version` on the instance, print the output, then stop the instance".

the sandbox blocks `import boto3`. the tool takes one argument, `code`, then runs that code inside an async function: every
aws call goes through `await call_boto3(service_name=..., operation_name=..., params={...})`, with the operation in
pascal case (`StartInstances`, not `start_instances`). `asyncio.sleep` works for polling. the script the agent sends:

```python
import asyncio

instance = "<instance-id>"
await call_boto3(service_name="ec2", operation_name="StartInstances", params={"InstanceIds": [instance]})
while True:
    r = await call_boto3(service_name="ssm", operation_name="DescribeInstanceInformation",
                         params={"Filters": [{"Key": "InstanceIds", "Values": [instance]}]})
    if r["InstanceInformationList"] and r["InstanceInformationList"][0]["PingStatus"] == "Online":
        break
    await asyncio.sleep(5)

cid = (await call_boto3(service_name="ssm", operation_name="SendCommand", params={
    "InstanceIds": [instance], "DocumentName": "AWS-RunShellScript",
    "Parameters": {"commands": ["nvidia-smi -L", "/usr/local/bin/blender --version | head -1"]}}))["Command"]["CommandId"]
while True:
    await asyncio.sleep(3)
    try:
        inv = await call_boto3(service_name="ssm", operation_name="GetCommandInvocation",
                               params={"CommandId": cid, "InstanceId": instance})
    except Exception:
        continue
    if inv["Status"] not in ("Pending", "InProgress", "Delayed"):
        break
print(inv["Status"], inv["StandardOutputContent"])

await call_boto3(service_name="ec2", operation_name="StopInstances", params={"InstanceIds": [instance]})
```

the tool answers with json: `status`, `stdout`, `stderr`, plus `api_calls`, one entry per aws call with the call status.
a read-only call, through `mcp-proxy-for-aws-cli` 2.0.1 with the us-east-1 endpoint, returned:

```json
{"status": "success", "stdout": "g5.2xlarge stopped spot\n", "stderr": null,
 "api_calls": [{"service": "ec2", "operation": "DescribeInstances", "status": "success", "n_items": {"Reservations": 1}}]}
```

a script with `import boto3` returns `"Code validation failed: Line 1: Blocked import: boto3"` without running. a call the
signing role may not make returns `AccessDeniedException` naming the role, so the sandbox acts under the caller's role,
nothing more. when spot has no capacity, `StartInstances` returns `InsufficientInstanceCapacity` inside `error`: retry later,
as in [spot.md](spot.md).

a start takes a minute or two, so the call may come back as a task. the agent then polls the task with
`aws___get_tasks`.

the full script, run against a stopped `t3.small` (the `g5.2xlarge` had no spot capacity that day; the calls are the
same), returned in 55 s:

```json
{"status": "success", "stdout": "Success Blender 5.2.5 LTS\n",
 "api_calls": [{"service": "ec2", "operation": "StartInstances", "status": "success"},
  {"service": "ssm", "operation": "DescribeInstanceInformation", "status": "success", "n_items": {"InstanceInformationList": 0}},
  {"service": "ssm", "operation": "DescribeInstanceInformation", "status": "success", "n_items": {"InstanceInformationList": 1}},
  {"service": "ssm", "operation": "SendCommand", "status": "success"},
  {"service": "ssm", "operation": "GetCommandInvocation", "status": "success"},
  {"service": "ec2", "operation": "StopInstances", "status": "success"}]}
```

`nvidia-smi -L` prints nothing on a cpu instance. on a gpu instance the same line lists the gpu.

verified 2026-12-14 by `aws___run_script` through the proxy: the tool list, the blocked import, the read call, the
access denied answer, the full start, send-command, stop script above.

## keep the permissions narrow

`aws___run_script` acts with whatever the signing role can do. point the profile at a role that holds only the
driver policy in [`iam/driver-policy.json`](../iam/driver-policy.json). that policy allows start, stop, send-command on
instances tagged `gpu-pool=true`, describe calls, get, put on one amazon s3 prefix. the agent can then render all day but
cannot launch, resize, or terminate anything. the aws security blog post
[understanding iam for managed aws mcp servers](https://aws.amazon.com/blogs/security/understanding-iam-for-managed-aws-mcp-servers/)
covers the condition keys that narrow the access further.
