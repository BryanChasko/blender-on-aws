#!/usr/bin/env python3
"""drive the blender ec2 instance with boto3 instead of the bash wrapper. same config as bin/blender-ec2.

    BLENDER_EC2_INSTANCE_ID=... BLENDER_EC2_PROFILE=... BLENDER_EC2_REGION=us-west-2 python3 instance.py status
    python3 instance.py up                       start the instance, wait for running and for the ssm agent
    python3 instance.py run 'nvidia-smi -L'      run one shell command on the instance, print the output
    python3 instance.py down                     stop the instance. the disk stays

the calls are the same ones aws___run_script makes in docs/aws-mcp.md: ec2 describe, start and stop, and ssm
send-command plus get-command-invocation. needs no s3 access unless the command itself moves files.
"""

import os
import sys
import time

import boto3


def clients():
    s = boto3.Session(profile_name=os.environ.get("BLENDER_EC2_PROFILE"), region_name=os.environ["BLENDER_EC2_REGION"])
    return s.client("ec2"), s.client("ssm")


def state(ec2, instance_id):
    r = ec2.describe_instances(InstanceIds=[instance_id])["Reservations"][0]["Instances"][0]
    return r["State"]["Name"], r["InstanceType"], r.get("InstanceLifecycle", "on-demand")


def ssm_online(ssm, instance_id):
    info = ssm.describe_instance_information(Filters=[{"Key": "InstanceIds", "Values": [instance_id]}])
    return bool(info["InstanceInformationList"]) and info["InstanceInformationList"][0]["PingStatus"] == "Online"


def run(ssm, instance_id, command, timeout=3600):
    cid = ssm.send_command(
        InstanceIds=[instance_id],
        DocumentName="AWS-RunShellScript",
        Parameters={"commands": [command], "executionTimeout": [str(timeout)]},
        TimeoutSeconds=60,
    )["Command"]["CommandId"]
    while True:
        time.sleep(3)
        try:
            inv = ssm.get_command_invocation(CommandId=cid, InstanceId=instance_id)
        except ssm.exceptions.InvocationDoesNotExist:
            continue
        if inv["Status"] not in ("Pending", "InProgress", "Delayed"):
            print(inv["StandardOutputContent"], end="")
            print(inv["StandardErrorContent"], end="", file=sys.stderr)
            return 0 if inv["Status"] == "Success" else 1


def main():
    instance_id = os.environ["BLENDER_EC2_INSTANCE_ID"]
    ec2, ssm = clients()
    cmd = sys.argv[1] if len(sys.argv) > 1 else "status"
    if cmd == "status":
        print("state=%s type=%s market=%s ssm=%s" % (*state(ec2, instance_id), ssm_online(ssm, instance_id)))
    elif cmd == "up":
        ec2.start_instances(InstanceIds=[instance_id])
        ec2.get_waiter("instance_running").wait(InstanceIds=[instance_id])
        while not ssm_online(ssm, instance_id):
            time.sleep(5)
        print("up")
    elif cmd == "run":
        return run(ssm, instance_id, sys.argv[2])
    elif cmd == "down":
        ec2.stop_instances(InstanceIds=[instance_id])
        print("stopping")
    else:
        print(__doc__)
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main())
