# comfyui next to blender on ec2

the comfyui and sdxl work behind these projects mostly ran on a local workstation: an amd rx 6700 xt with 12 gb
through rocm, about 25 to 35 s for one 1024x1024 sdxl image at 20 steps. lora training and some rendering ran on
ec2 `g5` spot. nothing about comfyui ties it to the workstation. the same box that renders blender can run it.

## the box

| need                 | pick                                                                                                       |
| -------------------- | ---------------------------------------------------------------------------------------------------------- |
| gpu                  | `g5.2xlarge` (a10g, 24 gb vram). sdxl and a stacked lora fit with room for a controlnet                    |
| system ram           | 32 gb. on 16 gb comfyui re-staged the model before every prompt: about 60 s a render for 7 s of sampling    |
| disk                 | 200 gb root for checkpoints, loras and the pip cache. a full root disk stops ssm from running anything     |
| image                | the deep learning base oss nvidia driver ami, same as the blender box                                      |

## setup that held up

- pin torch, torchvision and torchaudio together from the cuda index. an unpinned torch from a requirements file
  broke torchvision with `torchvision::nms does not exist`.
- run comfyui as a systemd service on `127.0.0.1:8188`. reach it with an ssm port forward
  (`aws ssm start-session --document-name AWS-StartPortForwardingSession --parameters portNumber=8188,localPortNumber=8188`),
  never with an open port. a port forward needs `ssm:StartSession`, which the restricted driver policy leaves out
  on purpose: run graphs through the comfyui http api from a `run` job instead.
- move models and outputs through s3, not through the port-forward tunnel. the tunnel ran at about 0.7 mb/s
  (4 minutes per 170 mb checkpoint). presigned s3 urls moved 1.4 gb of loras in about 2 minutes.
- instance-store nvme on the deep learning ami (`/opt/dlami/nvme`) is gone after a stop. anything kept there is
  rebuilt on every start. keep comfyui on the root volume if the box is stopped and started.
- kill comfyui by its unit, not by pattern. `pkill -f "ComfyUI/main.py"` missed `python main.py` and left 7 gb of
  vram held.

## blender and comfyui together

the useful bridge is render passes. blender renders depth, normal and line passes headless on the same gpu,
comfyui takes them as controlnet inputs, and the 3d layout drives the generated image. on a single a10g run them
one after the other, not at the same time: eevee and sdxl both want the vram.

## not done here yet

a measured sdxl render time on `g5.2xlarge`, and a working blender-pass-to-controlnet graph on ec2. the runbook for
the local version exists. the ec2 run does not.
