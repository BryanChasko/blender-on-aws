# status

## live resources

ids are shortened: `make state` prints the full ids. every item updates the matching row.

| instance | account profile | region | type | state | spot request | owner | checked |
| --- | --- | --- | --- | --- | --- | --- | --- |
| gpu instance, id in local state | aerospaceug-admin | us-west-2 | g6.xlarge spot, stopped | stopped | new request, persistent | this repo | 2026-12-15 rebuilt, see runbook |

other instances in both accounts belong to other projects. no gpu instance of this repo is running. spot quota in us-west-2: 8 vcpu in aerospaceug-admin, 32 in jitsi-video-hosting.

## history

| date | landed | live | owed |
| --- | --- | --- | --- |
| 2026-12-13 | first version: driver script, provisioning, iam policies, docs, examples, blog draft | public repo | g6 vulkan run, timed sdxl on ec2, blender pass to controlnet graph on ec2 |
| 2026-12-13 | readme v2: posed loops for fiona, rain, mayu with one guide each. section banners, interface screenshots from the instance, architecture diagram from the aws icons. cloudformation, cdk, sam samples. aws mcp, boto3 docs | public repo | no iac sample is deployed. the aws mcp script ran as plain boto3, not through the hosted sandbox (fixed by #9) |
| 2026-12-14 | procedural rewrite: numbered present-tense steps. `docs/scope.md` (limits, aws deadline cloud, private subnet endpoints). `docs/gpu-rendering.md` separates cycles optix from the eevee vulkan backend. spot failure procedure. the instance is named amazon ec2 instance everywhere: `bin/blender-ec2`, `BLENDER_EC2_*` env vars, s3 prefix `blender-ec2/`, iac logical ids, file names. `bin/check-words` bans vague words in prose | public repo | callers of the old script name or old env var names must switch to the new names |
| 2026-12-14 | `make state` (read only listing of instances, spot requests in both accounts, both regions), live resources table, cleanup of empty worktrees | public repo | items 1 to 6 of the open list |
| 2026-12-14 | item 1: `docs/assets/rain-wave.webp` from 1093074 to 256020 bytes (24 frames, 3.2 s loop, alpha quality 60), `bin/shrink-webp`, rain guide updated. local only, no ec2 | public repo | item 2 to 6 |
| 2026-12-14 | item 2: g6.xlarge spot run in jitsi us-west-2b. vulkan probe 13 s, optix frame 12 s, rain 433 s (peak 3456 mb), fiona 277 s (peak 2164 mb), all exit 0. probe engine name fixed to `BLENDER_EEVEE`. `examples/measure/measure.sh`. spot.md quota row relabeled | public repo | items 3 to 6 |
| 2026-12-14 | #10: `docs/infrastructure-as-code.md` records the validator results, the spot block in both templates. no deploy | public repo | #9, #8 |
| 2026-12-14 | readme opening, scope.md opening rewritten to say what the repo does. github about text rewritten. readme spot row matches spot.md | public repo | #9, #8 |
| 2026-12-14 | #9: `docs/aws-mcp.md` run script rewritten for the sandbox (`call_boto3`, no `import boto3`), real tool output pasted | public repo | #8 |
| 2026-12-14 | #8: `docs/restricted-session.md` gains a policy simulator check, the verified allow, deny table for the two bench roles. no instance launched | public repo | done: bench role widened (bryanchasko-bench pr 342), live run below |
| 2026-12-14 | #8 live: a bench session ran launch, up, put, run, get, status, down, terminate on one t3.small on-demand, every step exit 0, about 3 minutes. `bin/blender-ec2 run` now samples ram once before the 2 s sleep, so short jobs print `peak_ram_mib` | public repo | none for #8 |
| 2026-12-14 | #9 rest: the aws mcp start, send-command, stop script ran end to end through the hosted sandbox on a t3.small (55 s, every call success), output in `docs/aws-mcp.md` | public repo | none |
| 2026-12-15 | readme leads with the cpu path: rigging, animation, grease pencil, glb export measured on one c7a.2xlarge (0.2 s weights, 0.4 s glb, 22.9 s grease pencil frames). `docs/cpu-instances.md` records the run | public repo | gpu grease pencil sequence, the g5 spot re-run of the mcp nvidia line |
| 2026-12-15 | the g5.2xlarge (test instance, stopped) is terminated after the spot request was cancelled. a fresh g6.xlarge spot rebuilt from the repo reached READY in about 3 minutes, ran an optix job, exit 0. `docs/runbook.md` covers use, rebuild from nothing, removal | public repo | none |
| 2026-12-25 | snowflakes xmas job: g6.xlarge started from stopped, READY blender 5.2.5, 11 eevee stills in 10 s, peak ram 1268 mib, exit 0. stills fetched, tarballs deleted. instance stopped, verified. `examples/snowflakes/` holds the generator | branch `agent/20261225-snowflakes-ec2`, open review | builder center draft in writing-private |
| 2026-12-25 | snowflakes v2: modeled arms per the video flow, bevel plus auto smooth plus weighted normal. 11 stills in 7 s, peak ram 1132 mib, exit 0. tarballs deleted. stop issued, settling at last check | branch `agent/20261225-snowflakes-ec2`, open review | consolidated draft rewritten around the new set |
| 2026-12-25 | snowflakes v4: three-quarter camera, sun plus area fill, wider seed spread. 11 stills in 4 s, peak ram 1057 mib, exit 0. tarballs deleted. stop issued after fetch | branch `agent/20261225-snowflakes-ec2`, open review | procedure rewrite with commands plus before/after |
| 2026-12-25 | snowflakes desk run on blender-asl-spot-run4-g5 (a10g, jitsi account): same seeds, 11 stills in 14 s, exit 0, pixels match the g6 set. tarballs deleted, machine stopped, kept | branch `agent/20261225-snowflakes-ec2`, open review | per operator order, art runs on the desk machine |
| 2026-12-25 | snowflakes looks launch: desk g5 spot 0.4974 us-west-2a (g5.xlarge, Linux/UNIX). stop command `bin/blender-ec2 down` recorded before start, launch via `bin/blender-ec2 up` with desk env | branch `agent/20261225-snowflakes-ec2`, open review | 17 stills (top plus glow), fetch, stop, verify |
| 2026-12-25 | snowflakes looks run: desk g5 READY, blender 5.2.5, nvidia A10G, nvidia icd present. job `snowflakes-looks-01`: 17 stills in 8 s, peak ram 1470 mib, exit 0. fetched to local dir, 17 webp at quality 82 in writing assets, each opened, flake visible. job tarballs deleted, prefixes list empty. stop issued, state stopped verified, desk-probe prefixes belong to another run, left alone, disk kept, no terminate | branch `agent/20261225-snowflakes-ec2`, open review | merge review |

## cleanup

- first version: a g5.xlarge spot test instance (spot request cancelled, terminated), a c7a.2xlarge on-demand test instance (terminated). one g5.2xlarge spot instance stays, stopped
- readme v2: spot had no g5.2xlarge capacity. one g5.2xlarge on-demand instance rendered the loops, then was terminated. waiting for spot was the better call
- replaced, then deleted: `docs/assets/thank-you-fiona.webp`, `rain-turntable.webp`, `mayu-turntable.webp` (a raw sign on the bind pose, two turntables). `examples/sumerian-host/fetch.sh.x` (a stray copy of `examples/open-blend/fetch.sh`)
- job tarballs in the dns account bucket deleted. `.scratch/` deleted. the iac worktree, the diagram worktree deleted after the merge
- procedural rewrite: replaced, then deleted the banners `banner-opinion`, `banner-start`, `banner-iac`, `banner-mcp`, `banner-onbox`, `banner-built`. the vulkan backend doc became `docs/gpu-rendering.md`. new banners rendered on the local cpu, no ec2 launch. three word-rewrite worktrees deleted after the merge
- state step: removed the empty worktrees, branches `agent/20261214-webp`, `-g6`, `-iac` (no commits, exit 0 from `git worktree remove`, then `git branch -d`). the stale inbox lines for a g6 instance that no longer exists (describe-instances: InvalidInstanceID.NotFound) are replaced by one line
- item 1: scratch frames in `.scratch/webp/` (gitignored, deleted). the 48 frame file is replaced by the 24 frame file, old copy stays in git history
- item 2: the g6.xlarge spot instance (launched 2026-12-14 18:36, us-west-2b) stopped, spot request cancelled (exit 0), instance terminated (exit 0). s3 job objects under `run-blender/samples/` deleted, the prefix lists empty. about 25 minutes of g6 runtime
- #8 live: the t3.small test instance terminated (describe-instances: terminated). the two benchtest tarballs deleted, `run-blender/` lists 0 objects. both bench sessions the driver opened ended (http 200)
- #9 rest: the t3.small on-demand mcp test instance launched, stopped, terminated (exit 0). no spot request, no s3 objects
- cpu readme test: c7a.2xlarge on-demand, id in the terminal log only. launched, terminated, exit 0. s3 job prefix `cpurun` removed, 2 objects. the t3.small test instance is terminated. the mcp test instance is terminated.
- 2026-12-15 teardown: g5.2xlarge terminated. spot request sir-bq7g16yh cancelled. exit 0 for each. disk of about 100 gb gone. the g6 job `rebuild` is deleted, with the s3 tarballs of that job.
- snowflakes run: job `snowflakes-xmas-01` tarballs removed from the archive staging bucket prefix, both keys deleted. stop issued twice (normal, forced), slow aws-side settle, state stopped, disk kept. local png out dir stays in /tmp, outside the repo.
- looks run: job `snowflakes-looks-01` plus probe jobs `probe-looks`, `probe-vulkan`: in plus out tarballs deleted, prefixes list empty. desk machine stop issued after fetch, state stopped verified by describe-instances, disk kept, no terminate. local png out dir stays in /tmp, outside the repo.
- stuck send-command cancelled (`f6a81f6a`, InProgress on a stopping instance). the driver wait loop never times out. follow-up: bound that wait. reran the job clean after cancel as `snowflakes-xmas-04`.
- unnamed g5 terminated (no tags, 200 gb disk), spot request cancelled first, per operator order. desk g5 stopped after the art run, disk kept.
