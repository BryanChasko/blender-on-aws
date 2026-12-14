# render on the gpu, headless

blender has two separate gpu paths. pick the flags for the renderer the job uses, then prove the gpu does the
work. a wrong flag never errors: blender falls back to the cpu or to mesa's software opengl and keeps going.

| renderer                  | gpu api on nvidia                  | selected with                                                                  | wrong setup gives            |
| ------------------------- | ---------------------------------- | ------------------------------------------------------------------------------ | ---------------------------- |
| cycles                    | optix (or cuda)                    | `scene.cycles.device = "GPU"` and the optix device enabled in preferences, or `-- --cycles-device OPTIX` after the blender arguments | a cpu render                 |
| eevee, workbench, the ui  | blender's gpu backend: vulkan or opengl | `--gpu-backend vulkan` and no `DISPLAY`                                   | mesa software opengl         |

`--gpu-backend` has no effect on cycles. `--cycles-device` has no effect on eevee. a job that renders with both
needs both.

## the command

`bin/blender-ec2 run` exports this as `$BLENDER`:

```bash
env -u DISPLAY blender -b --factory-startup --gpu-backend vulkan --python-exit-code 1 -P job.py -- <args>
```

| flag                    | why                                                                                     |
| ----------------------- | --------------------------------------------------------------------------------------- |
| `env -u DISPLAY`        | a stray `DISPLAY` from the ssm or cloud-init environment sends eevee to x and mesa      |
| `-b`                    | background, no window                                                                   |
| `--factory-startup`     | ignore user prefs and addons, so every run starts from the same state                   |
| `--gpu-backend vulkan`  | eevee and workbench open the gpu through the nvidia vulkan driver                       |
| `--python-exit-code 1`  | a python exception exits non-zero, so `ssm send-command` reports the job as failed       |

for cycles, set the device in the job script. this is what every script in `examples/` does:

```python
prefs = bpy.context.preferences.addons["cycles"].preferences
prefs.compute_device_type = "OPTIX"
prefs.get_devices()
for d in prefs.devices:
    d.use = d.type == "OPTIX"
bpy.context.scene.cycles.device = "GPU"
```

## the environment

```bash
export HOME=/root
export XDG_RUNTIME_DIR=/root/xdg
mkdir -p "$XDG_RUNTIME_DIR" && chmod 700 "$XDG_RUNTIME_DIR"
```

ssm runs commands as root with no `HOME`, and blender needs `HOME` for the blender config. without `XDG_RUNTIME_DIR` some
vulkan paths log warnings. `bin/blender-ec2 run` sets both before the job command.

## prove the gpu path on every new instance and every new image

render one frame while sampling the gpu:

```bash
( for i in 1 2 3 4 5 6; do nvidia-smi --query-gpu=utilization.gpu,memory.used --format=csv,noheader; sleep 2; done ) &
env -u DISPLAY blender -b --factory-startup --gpu-backend vulkan \
  --python-expr "import bpy; s=bpy.context.scene; s.render.engine='BLENDER_EEVEE_NEXT'; s.render.filepath='/root/probe.png'; bpy.ops.render.render(write_still=True)"
wait
```

- pass: at least one sample above 0% and a few hundred mib used.
- fail: every sample at 0% and 1 mib. check `DISPLAY`, then `vulkaninfo --summary` for an nvidia device.
- for cycles, sample `nvidia-smi` the same way around a cycles render, and print
  `[(d.name, d.type, d.use) for d in prefs.devices]` in the job so the log shows which device rendered.

`provision/user-data.sh` runs the eevee probe at first boot and writes `READY` or `PROBE_FAILED`, which
`bin/blender-ec2 status` prints.

## measurements behind the eevee rule

one `g5.xlarge` (nvidia a10g, 24 gb), blender 5.2.5, amazon linux 2023, 2026-12.

| setup                                   | result                                                            |
| --------------------------------------- | ----------------------------------------------------------------- |
| `xvfb-run blender -b ...`               | 7 eevee tiles in 27 minutes. `nvidia-smi` at 0% and 1 mib          |
| `blender -b ...`, no display, default   | an empty scene in 27.7 s, shader compile included                 |
| `blender -b --gpu-backend vulkan ...`   | 11 tiles in 13 s, the gpu busy the whole time                     |

the vulkan tiles match the opengl tiles pixel for pixel (mean absolute difference 0.0). the backend changes the
speed and nothing else.

xvfb gives blender a display, blender opens an opengl context on that display, and the context is mesa's software renderer
(llvmpipe), not the nvidia driver. use xvfb only for interface screenshots
([`examples/screenshots`](../examples/screenshots)), never for renders.
