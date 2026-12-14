# status

| date | landed | live | owed |
| --- | --- | --- | --- |
| 2026-12-13 | first version: blender-box, provisioning, iam, docs, examples, blog draft | public repo | g6 vulkan run, timed sdxl on ec2, blender pass to controlnet graph on ec2 |
| 2026-12-13 | readme v2: posed loops for fiona, rain and mayu with a guide each, eight blender section banners, ui screenshots from the box, architecture diagram from the aws icons, cloudformation, cdk and sam samples, aws-mcp and boto3 docs | public repo | none of the iac samples is deployed. the aws-mcp run script was run as plain boto3, not through the hosted sandbox |

## cleanup

- test boxes created and removed the same session: a g5.xlarge spot (spot request cancelled, terminated) and a c7a.2xlarge on-demand (terminated). one g5.2xlarge spot test box remains, stopped after the session
- readme v2 session: spot had no g5.2xlarge capacity, so one g5.2xlarge on-demand box was launched for the renders and terminated at the end. the stopped spot box is kept
- replaced and deleted: `docs/assets/thank-you-fiona.webp`, `rain-turntable.webp`, `mayu-turntable.webp` (raw sign on the bind pose and turntables), `examples/sumerian-host/fetch.sh.x` (a stray copy of `examples/open-blend/fetch.sh`)
- job tarballs under `blender-box/` in the dns account bucket removed at the end; `.scratch/` removed; the iac and diagram worktrees removed after their branches were merged into this one
