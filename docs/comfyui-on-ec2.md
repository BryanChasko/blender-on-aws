# comfyui next to blender on ec2

comfyui runs on the same instance that renders blender. for scale: an amd rx 6700 xt workstation (12 gb, rocm) makes
one 1024x1024 sdxl image at 20 steps in about 25 to 35 s. a `g5.2xlarge` is not timed here yet.

## the instance

| need                 | pick                                                                                                       |
| -------------------- | ---------------------------------------------------------------------------------------------------------- |
| gpu                  | `g5.2xlarge` (a10g, 24 gb vram). sdxl plus a stacked lora fit with room for a controlnet                   |
| system ram           | 32 gb. on 16 gb comfyui re-stages the model before every prompt: about 60 s a render for 7 s of sampling    |
| disk                 | 200 gb root for checkpoints, loras, the pip cache. a full root disk stops ssm from running anything        |
| image                | the deep learning base oss nvidia driver ami, same as the blender instance                                      |

## setup

- pin torch, torchvision, torchaudio together from the cuda index. an unpinned torch from a requirements file
  breaks torchvision with `torchvision::nms does not exist`.
- run comfyui as a systemd service on `127.0.0.1:8188`. reach comfyui with an ssm port forward
  (`aws ssm start-session --document-name AWS-StartPortForwardingSession --parameters portNumber=8188,localPortNumber=8188`),
  never with an open port. a port forward needs `ssm:StartSession`, which the restricted driver policy leaves out
  on purpose. run graphs through the comfyui http api from a `run` job instead.
- move models, outputs through s3, not through the port-forward tunnel. the tunnel moves about 0.7 mb/s
  (4 minutes per 170 mb checkpoint). presigned s3 urls move 1.4 gb of loras in about 2 minutes.
- instance-store nvme on the deep learning ami (`/opt/dlami/nvme`) is gone after a stop. anything kept there is
  rebuilt on every start. keep comfyui on the root volume when the instance is stopped, then started.
- kill comfyui by the systemd unit, not by pattern. `pkill -f "ComfyUI/main.py"` misses `python main.py`. the miss
  leaves 7 gb of vram held.

## blender with comfyui

the useful bridge is render passes. blender renders depth, normal, line passes headless on the same gpu. comfyui takes
them as controlnet inputs. the 3d layout drives the generated image. on a single a10g, run them one after the other,
not at the same time. eevee, sdxl both want the vram.

## not covered yet

a measured sdxl render time on `g5.2xlarge` is not covered yet. the same holds for a working blender-pass-to-controlnet
graph on ec2. the runbook for the local version exists. the ec2 run does not.
