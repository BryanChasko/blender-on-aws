# run on spot

spot costs less than on-demand. spot capacity can also be reclaimed, or missing at launch. this repo uses one
persistent spot request that stops the instance on interruption. the disk survives with the installed blender on
the disk. the steps below handle each failure the request runs into.

## before launch

1. check the quota. `all g and vt spot instance requests` counts vcpus: 8 for one `g5.2xlarge`.

   ```bash
   aws service-quotas get-service-quota --service-code ec2 --quota-code L-3819A6DF --profile <p> --region us-west-2
   ```

2. price the zones. the cheapest zone moves from day to day.

   ```bash
   aws ec2 describe-spot-price-history --instance-types g5.2xlarge --product-descriptions Linux/UNIX \
     --start-time "$(date -u +%FT%TZ)" --profile <p> --region us-west-2
   ```

3. size the instance once. a spot instance cannot change type, even when stopped (`UnsupportedOperation`). take
   `g5.2xlarge` (32 gb) unless the job is known to fit in 16 gb.

## when a launch or a start fails

| error                              | cause                                                       | do this                                                                                       |
| ---------------------------------- | ----------------------------------------------------------- | --------------------------------------------------------------------------------------------- |
| `InsufficientInstanceCapacity`     | no spot capacity for that type in that zone right now       | retry every few minutes, or launch in a subnet in another zone. in one test capacity came back 3 minutes after a miss |
| `MaxSpotInstanceCountExceeded`     | running spot instances fill the vcpu quota. a stopped spot instance showed 0 vcpu in the `AWS/Usage` `G/Spot` metric (verified 2026-12-14 by `aws cloudwatch get-metric-statistics`). whether a stopped instance blocks a launch is untested | cancel the old request, terminate the old instance. or raise the quota                        |
| `UnsupportedOperation` on resize   | spot instances cannot change type                           | launch a new instance of the right size, then remove the old one (below)                      |
| `up` waits, ssm never comes online | the instance started, but the agent has not registered yet  | wait for `PingStatus` `Online`. a fresh `g5.xlarge` takes about 25 s                          |

on-demand (`MARKET=ondemand` in `provision/launch.sh`) skips the capacity wait at a higher hourly price. reserve
on-demand for a deadline, not as the default.

## while the instance runs

- one job is one folder: one tarball in, one tarball out. an interruption loses only the job in flight.
- write results to `out/` as each result finishes.
- spot posts a two-minute warning on the instance metadata service at `/latest/meta-data/spot/instance-action`. a
  long batch can poll that path, then push partial results.
- keep nothing on the instance that cannot be rebuilt. the instance is a cache: blender, packages, downloaded
  assets.
- after an interruption the request starts the instance again when capacity returns. to keep the instance off,
  stop the instance by hand: a user stop disables the request until the next `up`.

## remove an instance

cancel the request first. a persistent request replaces a terminated instance.

```bash
SIR=$(aws ec2 describe-instances --instance-ids <id> --query 'Reservations[0].Instances[0].SpotInstanceRequestId' \
  --output text --profile <p> --region us-west-2)
aws ec2 cancel-spot-instance-requests --spot-instance-request-ids "$SIR" --profile <p> --region us-west-2
aws ec2 terminate-instances --instance-ids <id> --profile <p> --region us-west-2
```
