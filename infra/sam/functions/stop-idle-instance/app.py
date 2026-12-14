"""stop an idle blender gpu instance.

one scheduled run: if the instance is running, send one shell command over ssm that reports whether a blender
process runs, plus the gpu utilization. stop the instance only when no blender process runs with the gpu at 0 percent.
any other answer (a failed command, no nvidia-smi on a cpu instance, a missing field) keeps the instance running.
"""
import os
import time

import boto3

ssm = boto3.client("ssm")
ec2 = boto3.client("ec2")

# "[b]lender -b" matches a blender process but not this command line, because the shell that runs this text
# carries the literal "[b]lender -b", while the regex needs "blender -b". a plain "blender -b" pattern would match
# the ssm shell itself, so the instance would never go idle.
SHELL_COMMAND = (
    'if pgrep -f "[b]lender -b" >/dev/null; then echo blender=running; else echo blender=idle; fi; '
    "echo gpu=$(nvidia-smi --query-gpu=utilization.gpu --format=csv,noheader,nounits 2>/dev/null | head -n 1)"
)
PENDING = ("Pending", "InProgress", "Delayed")
POLL_SECONDS = 5
POLL_ATTEMPTS = 12


def decide(status, stdout):
    """return (stop, reason) for one finished ssm invocation."""
    if status != "Success":
        return False, f"command status is {status}, keep running"
    fields = {}
    for token in stdout.split():
        key, sep, value = token.partition("=")
        if sep:
            fields[key] = value
    if fields.get("blender") == "running":
        return False, "blender is running, keep running"
    if fields.get("blender") != "idle":
        return False, "blender state missing from output, keep running"
    if fields.get("gpu") != "0":
        return False, f"gpu utilization is {fields.get('gpu', '')!r}, keep running"
    return True, "no blender process and gpu at 0 percent"


def wait_for_invocation(command_id, instance_id, sleep=time.sleep):
    """poll until the command leaves pending. return the invocation, or the last one seen."""
    invocation = {"Status": "Pending", "StandardOutputContent": ""}
    for _ in range(POLL_ATTEMPTS):
        try:
            invocation = ssm.get_command_invocation(CommandId=command_id, InstanceId=instance_id)
        except ssm.exceptions.InvocationDoesNotExist:
            invocation = {"Status": "Pending", "StandardOutputContent": ""}
        if invocation["Status"] not in PENDING:
            break
        sleep(POLL_SECONDS)
    return invocation


def handler(event, context):
    instance_id = os.environ["INSTANCE_ID"]
    reservation = ec2.describe_instances(InstanceIds=[instance_id])["Reservations"][0]
    state = reservation["Instances"][0]["State"]["Name"]
    if state != "running":
        return {"instance": instance_id, "action": "none", "reason": f"instance is {state}"}

    sent = ssm.send_command(
        InstanceIds=[instance_id],
        DocumentName="AWS-RunShellScript",
        Parameters={"commands": [SHELL_COMMAND]},
        TimeoutSeconds=60,
        Comment="stop-idle-instance idle check",
    )
    invocation = wait_for_invocation(sent["Command"]["CommandId"], instance_id)
    stop, reason = decide(invocation["Status"], invocation.get("StandardOutputContent", ""))
    if stop:
        ec2.stop_instances(InstanceIds=[instance_id])
        return {"instance": instance_id, "action": "stopped", "reason": reason}
    return {"instance": instance_id, "action": "none", "reason": reason}
