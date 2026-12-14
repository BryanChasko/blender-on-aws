# architecture

one gpu instance in a default amazon vpc public subnet. an operator session drives the instance with `bin/blender-ec2`.
aws systems manager runs the commands. amazon s3 carries the files. iam keeps the two roles apart. nothing connects in.

![blender on aws architecture](assets/architecture.svg)

## the numbered arrows

1. `start-instances`: `bin/blender-ec2 up` starts the stopped spot instance with `ec2 start-instances`, then waits for aws systems manager.
2. `put in.tar.gz`: `put <job> <dir>` tars the folder, then uploads the tarball to `blender-ec2/<job>/in.tar.gz` in amazon s3.
3. `ssm send-command`: `run <job> '<cmd>'` sends one `AWS-RunShellScript` command to the instance. aws systems manager runs the command
   on the instance over the aws systems manager agent, so the instance needs no inbound port.
4. `get out.tar.gz`: `get <job> <dir>` downloads `blender-ec2/<job>/out.tar.gz`, then unpacks the tarball locally.
5. `stop-instances`: `down` stops the instance with `ec2 stop-instances`. the disk stays. the spot request resumes the instance later.

the driver role makes arrows 1, 3, 5 possible only for instances tagged `gpu-pool=true`. the amazon s3 arrows need only get, put on
the one prefix. the instance role carries `AmazonSSMManagedInstanceCore`. the instance role also covers the same prefix.

the dashed panel is optional. an amazon eventbridge schedule invokes the aws lambda function `stop-idle-instance`, which stops the
instance through the APIs of aws systems manager, amazon ec2. the aws sam template in `infra/sam` deploys the stopper. the run path
above does not depend on the stopper.

the outbound-only rule: aws systems manager traffic leaves the instance over the subnet's default route. amazon s3 traffic leaves
the same way. no inbound rule, key pair or ssh port exists. see [drive-over-ssm.md](drive-over-ssm.md). see [restricted-session.md](restricted-session.md) too.

## regenerate

```bash
python3 tools/diagram/build_diagram.py --icons <unzipped aws architecture icon package>
```

the generator uses only the python standard library. the generator inlines the official 48 px service icons plus the group icons,
unmodified, so the svg has no external references.

## credit

the icons come from the aws architecture icons package, see <https://aws.amazon.com/architecture/icons/>.
