# drive the instance over ssm

every command reaches the instance through `aws ssm send-command` with the `AWS-RunShellScript` document. every file
moves through s3. there is no ssh, no key pair and no open port.

## why

- no inbound rules means nothing to scan and nothing to rotate.
- the same calls work from a laptop, aws cloudshell, a sandboxed agent session or a scheduled job.
- iam decides who can run what, per instance tag, and cloudtrail records every command.

## the loop `bin/blender-ec2` runs

1. `up`: `ec2 start-instances` when stopped, then poll `ssm describe-instance-information` until `PingStatus` is
   `Online`. a fresh `g5.xlarge` spot launch in an earlier project reached running in 12 s and ssm online in 23 s.
2. `put <job> <dir>`: tar the folder and `s3 cp` the tarball to `<prefix>/<job>/in.tar.gz`.
3. `run <job> '<cmd>'`: send one script that
   - sets `HOME`, `XDG_RUNTIME_DIR` and `$BLENDER`
   - makes a fresh `/root/jobs/<job>/` with `in/` and `out/`
   - pulls and unpacks `in.tar.gz`
   - runs the job command with output to `out/stdout.log`, sampling ram every 2 seconds
   - writes `out/job.txt` (`seconds=` and `peak_ram_mib=`)
   - tars `out/` to `<prefix>/<job>/out.tar.gz`
   - prints the last 60 log lines and exits with the job command's exit code
4. `get <job> <dir>`: `s3 cp` the out tarball and unpack the tarball.
5. `down`: `ec2 stop-instances`.

one tarball per direction is deliberate. the design needs only `s3:GetObject` and `s3:PutObject` on one prefix, with no
list and no delete. that fits roles the operator does not control, such as a shared sandbox role.

## limits to know

| limit                                                  | what to do                                                                                       |
| ------------------------------------------------------ | ------------------------------------------------------------------------------------------------ |
| `get-command-invocation` returns at most 24,000 characters of stdout | keep logs in `out/` and read them after `get`. the wrapper prints only the last 60 lines |
| `executionTimeout` defaults to 3,600 s in the document | `blender-ec2 run <job> '<cmd>' <seconds>` sets the timeout per job                                       |
| a command that runs past its timeout shows `TimedOut`  | ssm stops waiting, but the process may still run. check with `status` before starting another    |
| a full root disk breaks ssm entirely                   | even `echo` fails with no output. keep caches and downloads under `/root/jobs`, sized to the disk |
| the ssm agent runs commands as root                    | `HOME` is not set. blender needs `HOME`, so the preamble sets `HOME`                                     |

## a minimal call without the wrapper

```bash
cid=$(aws ssm send-command --instance-ids <id> --document-name AWS-RunShellScript \
  --parameters 'commands=["cat /root/blender-ec2-ready","nvidia-smi --query-gpu=name --format=csv,noheader"]' \
  --query Command.CommandId --output text --region us-west-2)
sleep 5
aws ssm get-command-invocation --command-id "$cid" --instance-id <id> \
  --query StandardOutputContent --output text --region us-west-2
```
