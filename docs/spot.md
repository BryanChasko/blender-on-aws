# spot, from what actually happened

every row is something that happened on these projects in nov and dec 2026, in us-west-2.

| what happened                                                                                              | what to do                                                                                                        |
| ---------------------------------------------------------------------------------------------------------- | ----------------------------------------------------------------------------------------------------------------- |
| a `g5.xlarge` spot box was reclaimed twice in one 90-minute window, then again 40 minutes later             | use a persistent request that stops on interruption. the disk stays, and `up` brings it back                       |
| after an interruption the persistent request started the box again on its own when capacity returned       | that is the design. a box you meant to leave off will come back: stop it yourself, which disables the request      |
| on-demand and spot both had no capacity for `g6.xlarge`, `g5.xlarge`, `g6.2xlarge` and `g5.2xlarge` in two zones | wait and retry. three minutes later a `g5.xlarge` spot came up, running in 12 s and on ssm in 23 s              |
| spot in us-west-2 read $0.39 (`g6.xlarge`, 2d) to $0.83 (`g5.xlarge`, 2b) on one day                       | price each zone at launch. the cheapest zone moves day to day                                                     |
| `modify-instance-attribute --instance-type` on a stopped spot instance: `UnsupportedOperation`             | size right the first time. `g5.2xlarge` (32 gb) unless the job is known small                                      |
| the second spot launch failed with `MaxSpotInstanceCountExceeded`                                          | a stopped persistent spot instance still counts against the spot vcpu quota. cancel and terminate what you replace |
| terminating a persistent spot instance without cancelling its request                                       | the request launches a new one. cancel the request first, then terminate                                          |

## make work survive an interruption

- one job, one folder, one tarball in, one tarball out. a reclaimed box loses only the job in flight.
- write outputs to `out/` as you go. a rerun of the same job name starts clean.
- spot gives a two-minute warning on the instance metadata endpoint
  (`/latest/meta-data/spot/instance-action`). a long batch can poll it and push partial results.
- keep anything you cannot rebuild off the box. the box is a cache: blender, packages and downloaded assets.
