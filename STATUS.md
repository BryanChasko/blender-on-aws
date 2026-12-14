# status

| date | landed | live | owed |
| --- | --- | --- | --- |
| 2026-12-13 | first version: driver script, provisioning, iam policies, docs, examples, blog draft | public repo | g6 vulkan run, timed sdxl on ec2, blender pass to controlnet graph on ec2 |
| 2026-12-13 | readme v2: posed loops for fiona, rain, mayu with one guide each. section banners, interface screenshots from the instance, architecture diagram from the aws icons. cloudformation, cdk, sam samples. aws mcp, boto3 docs | public repo | no iac sample is deployed. the aws mcp script ran as plain boto3, not through the hosted sandbox |
| 2026-12-14 | procedural rewrite: numbered present-tense steps. `docs/scope.md` (limits, aws deadline cloud, private subnet endpoints). `docs/gpu-rendering.md` separates cycles optix from the eevee vulkan backend. spot failure procedure. the instance is named amazon ec2 instance everywhere: `bin/blender-ec2`, `BLENDER_EC2_*` env vars, s3 prefix `blender-ec2/`, iac logical ids, file names. `bin/check-words` bans vague words in prose | public repo | callers of the old script name or old env var names must switch to the new names |

## cleanup

- first version: a g5.xlarge spot test instance (spot request cancelled, terminated), a c7a.2xlarge on-demand test instance (terminated). one g5.2xlarge spot instance stays, stopped
- readme v2: spot had no g5.2xlarge capacity. one g5.2xlarge on-demand instance rendered the loops, then was terminated. waiting for spot was the better call
- replaced, then deleted: `docs/assets/thank-you-fiona.webp`, `rain-turntable.webp`, `mayu-turntable.webp` (a raw sign on the bind pose, two turntables). `examples/sumerian-host/fetch.sh.x` (a stray copy of `examples/open-blend/fetch.sh`)
- job tarballs in the dns account bucket deleted. `.scratch/` deleted. the iac worktree, the diagram worktree deleted after the merge
- procedural rewrite: replaced, then deleted the banners `banner-opinion`, `banner-start`, `banner-iac`, `banner-mcp`, `banner-onbox`, `banner-built`. the vulkan backend doc became `docs/gpu-rendering.md`. new banners rendered on the local cpu, no ec2 launch. three word-rewrite worktrees deleted after the merge
