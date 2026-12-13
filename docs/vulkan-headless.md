# vulkan headless

the single most useful fact in this repo: on an nvidia ec2 box, blender renders eevee on the gpu only when you
ask for the vulkan backend and give it no display.

```bash
env -u DISPLAY blender -b --factory-startup --gpu-backend vulkan --python-exit-code 1 -P job.py -- <args>
```

## what was measured

all on one `g5.xlarge` (nvidia a10g, 24 gb), blender 5.2.5, amazon linux 2023 base.

| setup                                   | result                                                            |
| --------------------------------------- | ----------------------------------------------------------------- |
| `xvfb-run blender -b ...`               | 7 eevee tiles in 27 minutes. `nvidia-smi` showed 0% and 1 mib used |
| `blender -b ...`, no display, default   | an empty scene took 27.7 s, shader compile included               |
| `blender -b --gpu-backend vulkan ...`   | 11 thumb tiles in 13 s, the gpu busy the whole time               |

the vulkan tiles matched the opengl tiles pixel for pixel (mean absolute difference 0.0), so switching backends
changed the speed and nothing else.

xvfb is the trap. it gives blender a display, blender opens an opengl context on it, and that context is mesa's
software renderer (llvmpipe), not the nvidia driver. nothing errors. it is just about 100 times slower.

## the flags

| flag                    | why                                                                                       |
| ----------------------- | ----------------------------------------------------------------------------------------- |
| `env -u DISPLAY`        | a stray `DISPLAY` from an ssm or cloud-init environment sends blender back to x and mesa   |
| `-b`                    | background, no window                                                                     |
| `--factory-startup`     | ignore user prefs and addons, so every run starts from the same state                     |
| `--gpu-backend vulkan`  | open the gpu through the nvidia vulkan driver instead of opengl                           |
| `--python-exit-code 1`  | a python exception exits non-zero, so `ssm send-command` reports the job as failed         |

## environment the box needs

```bash
export HOME=/root
export XDG_RUNTIME_DIR=/root/xdg
mkdir -p "$XDG_RUNTIME_DIR" && chmod 700 "$XDG_RUNTIME_DIR"
```

ssm runs commands as root with a thin environment. without `HOME` blender has nowhere for its config. without
`XDG_RUNTIME_DIR` some vulkan and gpu paths log warnings. `bin/blender-box run` sets both before your command and
exports the full blender command as `$BLENDER`.

## prove the gpu is doing the work

run this once on a new box. it renders one frame and samples the gpu while it does.

```bash
( for i in 1 2 3 4 5 6; do nvidia-smi --query-gpu=utilization.gpu,memory.used --format=csv,noheader; sleep 2; done ) &
env -u DISPLAY blender -b --factory-startup --gpu-backend vulkan \
  --python-expr "import bpy; s=bpy.context.scene; s.render.engine='BLENDER_EEVEE_NEXT'; s.render.filepath='/root/probe.png'; bpy.ops.render.render(write_still=True)"
wait
```

pass: at least one sample above 0% and a few hundred mib used. fail: every sample at 0% and 1 mib, which means
blender fell back to software. check `DISPLAY`, then `vulkaninfo --summary` for an nvidia device.

## cycles is different

cycles does not use the viewport backend at all. on nvidia it renders through cuda or optix, which you set in
the scene or with `--cycles-device OPTIX`. the vulkan flag is for eevee, workbench and anything that draws through
the gpu module.
