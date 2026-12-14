# architecture

one gpu box in a default vpc public subnet. a session drives it with `bin/blender-box`: aws systems manager
runs the commands, amazon s3 carries the files, and iam keeps the two roles apart. nothing connects in.

![blender on aws architecture](assets/architecture.svg)

## the numbered arrows

1. `start-instances`: `bin/blender-box up` starts the stopped spot box with `ec2 start-instances`, then waits for ssm.
2. `put in.tar.gz`: `put <job> <dir>` tars the folder and uploads it to `blender-box/<job>/in.tar.gz` in s3.
3. `ssm send-command`: `run <job> '<cmd>'` sends one `AWS-RunShellScript` command to the box. systems manager runs it
   on the box over the ssm agent, so the box needs no inbound port.
4. `get out.tar.gz`: `get <job> <dir>` downloads `blender-box/<job>/out.tar.gz` and unpacks it locally.
5. `stop-instances`: `down` stops the box with `ec2 stop-instances`. the disk stays, and the spot request resumes the box later.

the driver role makes arrows 1, 3 and 5 possible only for instances tagged `gpu-pool=true`. the s3 arrows need
get and put on the one prefix, and nothing else. the box instance role carries `AmazonSSMManagedInstanceCore` and the
same prefix.

the dashed panel is optional. an amazon eventbridge schedule invokes the aws lambda function `stop-idle-box`, which
stops the box through ssm and ec2. an aws sam template can deploy it. the run path above does not need it.

the outbound-only rule: ssm and s3 traffic leaves the box over its default route. no inbound rule, key pair or ssh
port exists. see [drive-over-ssm.md](drive-over-ssm.md) and [restricted-session.md](restricted-session.md).

## regenerate

```bash
python3 tools/diagram/build_diagram.py --icons <unzipped aws architecture icon package>
```

the generator uses only the python standard library. it inlines the official 48 px service icons and the group icons
unmodified, so the svg has no external references.

## credit

the icons come from the aws architecture icons package, see <https://aws.amazon.com/architecture/icons/>.
