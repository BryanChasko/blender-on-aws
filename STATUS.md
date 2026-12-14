# status

| date | landed | live | owed |
| --- | --- | --- | --- |
| 2026-12-13 | first version: blender-ec2, provisioning, iam, docs, examples, blog draft | public repo | g6 vulkan run, timed sdxl on ec2, blender pass to controlnet graph on ec2 |
| 2026-12-13 | readme v2: posed loops for fiona, rain and mayu with a guide each, eight blender section banners, ui screenshots from the instance, architecture diagram from the aws icons, cloudformation, cdk and sam samples, aws-mcp and boto3 docs | public repo | none of the iac samples is deployed. the aws-mcp run script was run as plain boto3, not through the hosted sandbox |
| 2026-12-14 | procedural rewrite: present-tense numbered steps, docs/scope.md (limits, aws deadline cloud, private subnet endpoints), docs/gpu-rendering.md separates cycles optix from the eevee vulkan backend, spot failure procedure; the old short name renamed to amazon ec2 instance everywhere: `bin/blender-ec2`, `BLENDER_EC2_*` env vars, s3 prefix `blender-ec2/`, iac logical ids, file names | public repo | callers of the old script and env var names must switch to the new names |

## cleanup

- test instances created and removed the same session: a g5.xlarge spot (spot request cancelled, terminated) and a c7a.2xlarge on-demand (terminated). one g5.2xlarge spot test instance remains, stopped after the session
- readme v2 session: spot had no g5.2xlarge capacity, so one g5.2xlarge on-demand instance was launched for the renders and terminated at the end. the stopped spot instance is kept
- replaced and deleted: `docs/assets/thank-you-fiona.webp`, `rain-turntable.webp`, `mayu-turntable.webp` (raw sign on the bind pose and turntables), `examples/sumerian-host/fetch.sh.x` (a stray copy of `examples/open-blend/fetch.sh`)
- job tarballs under `blender-ec2/` in the dns account bucket removed at the end; `.scratch/` removed; the iac and diagram worktrees removed after their branches were merged into this one
- procedural rewrite: replaced and deleted the banners `banner-opinion`, `banner-start`, `banner-iac`, `banner-mcp`, `banner-onbox`, `banner-built`; renamed `docs/vulkan-headless.md` to `docs/gpu-rendering.md`. the new banners rendered on the local cpu, no ec2 launched
