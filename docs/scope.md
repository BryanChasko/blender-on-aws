# scope: what this repo covers, what to use instead

this repo is a procedure for one person or one agent driving one amazon ec2 gpu instance. the jobs are headless
batches: exports, character loops, short renders. each job travels over aws systems manager with amazon s3. this
repo is not a render farm. this repo is not a reference architecture. the repo is experimental, with one
maintainer, no releases: pin a commit before depending on the repo.

## covered

| area           | what the repo provides                                                                                   |
| -------------- | -------------------------------------------------------------------------------------------------------- |
| one gpu instance | `g5.xlarge` or `g5.2xlarge` (nvidia a10g), persistent spot or on-demand, launched by script or iac     |
| control        | `bin/blender-ec2` (aws cli), `examples/aws-api/instance.py` (boto3), or the aws mcp server from a coding agent |
| renderers      | cycles on optix, eevee on vulkan, workbench on vulkan, cycles on a cpu instance. see [gpu-rendering.md](gpu-rendering.md) |
| permissions    | an admin launches once. a narrow driver role starts, runs, stops tagged instances                        |
| workloads      | any headless blender python job. the examples cover character rigs, glb export, animated webp loops      |

## not covered: what to use

| need                                                         | why this repo is the wrong tool                                          | use instead |
| ------------------------------------------------------------ | ------------------------------------------------------------------------ | ----------- |
| many frames across many machines, job queues, retries per task, several artists | one instance runs one job at a time. no queue           | [aws deadline cloud](https://aws.amazon.com/deadline-cloud/): managed farms, queues, fleets, with a blender submitter |
| shared asset storage, shared output storage                  | every job carries the job inputs in a tarball. outputs return the same way | amazon efs or amazon fsx mounted on the workers |
| a private subnet with no internet route                      | the layout uses a public subnet. first boot downloads blender            | the steps below |
| multi-gpu instances, `g6` (nvidia l4), `p` instances         | only the a10g on `g5` is measured                                        | measure first with the probe in [gpu-rendering.md](gpu-rendering.md) |
| windows, or the blender interface over remote desktop        | linux only, headless only                                                | amazon dcv on a windows or linux gpu instance |
| heavy simulation baking, compositing at scale, archviz       | the scripts run, but no example covers those jobs. nothing is measured   | the same `run` loop with a custom script, sized from a test job |

## a private subnet

the instance needs four things from the internet today:

1. aws systems manager: interface endpoints `com.amazonaws.<region>.ssm`, `com.amazonaws.<region>.ssmmessages`,
   `com.amazonaws.<region>.ec2messages`. the endpoint security group allows inbound 443 from the instance subnet.
2. amazon s3 for job tarballs, plus agent updates: a gateway endpoint `com.amazonaws.<region>.s3` on the subnet
   route table.
3. blender with the blender packages: first boot downloads blender from `download.blender.org`, then installs dnf
   packages. bake an ami from an instance that finished first boot. the other option: mirror the blender tarball
   into a private s3 prefix, then change `provision/user-data.sh` to fetch the tarball from there.
4. asset fetches in the examples (studio.blender.org, github): put the assets in s3. send the assets in the job
   tarball.

aws systems manager setup for endpoints:
[use vpc endpoints for systems manager](https://docs.aws.amazon.com/systems-manager/latest/userguide/setup-create-vpc.html).
nothing in this repo creates the endpoints. the private layout is not tested here.

## operating risks

| risk                                                  | handling                                                          |
| ----------------------------------------------------- | ----------------------------------------------------------------- |
| spot capacity runs out, quota held by a stopped instance | [spot.md](spot.md): retry, change zone, cancel before terminate |
| a silent cpu or software-opengl render                | probe every new instance, every new image: [gpu-rendering.md](gpu-rendering.md) |
| a job that outlives the ssm timeout                   | `TimedOut` does not stop the process. check `status` before the next job |
| an instance left running                              | `down` after every session, or deploy the idle stopper in `infra/sam` |
| breaking changes in the scripts                       | pin a commit. `make check` validates scripts, templates. behavior on aws is not tested |
