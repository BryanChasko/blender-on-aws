# status

| date | landed | live | owed |
| --- | --- | --- | --- |
| 2026-12-13 | first version: blender-box, provisioning, iam, docs, examples, blog draft | public repo | g6 vulkan run, timed sdxl on ec2, blender pass to controlnet graph on ec2 |

## cleanup

- test boxes created and removed the same session: a g5.xlarge spot (spot request cancelled, terminated) and a c7a.2xlarge on-demand (terminated). one g5.2xlarge spot test box remains, stopped after the session
