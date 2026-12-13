# cpu boxes

a box without a gpu is fine for blender work that never opens the gpu renderer: exporting clips, baking and
checking animation, running python tests, converting gltf to glb, and cycles on the cpu. it is the wrong box for
eevee and workbench.

## measured, same file, same day

the blender studio character rain (`rain/v4`, 18 visible meshes), a 600x720 turntable, blender 5.2.5, 2026-12-13.

| box                                     | eevee                                   | cycles, 64 samples                   |
| --------------------------------------- | --------------------------------------- | ------------------------------------ |
| `g5.2xlarge` (a10g), vulkan             | 24 frames in 23 s, file load included   | 4 frames in 25 s on optix, first-run kernel setup included |
| `c7a.2xlarge` (8 amd epyc cores), no gpu | 4 frames in 676 s, about 170 s a frame  | 4 frames in 16 s on the cpu          |

eevee on the cpu box is about 170 times slower per frame. blender found no gpu, opened an egl context on mesa's
software renderer, logged `EGL_BAD_MATCH` three times and rendered anyway. nothing failed. it was just slow.

cycles at 64 samples on 600x720 was faster on 8 cpu cores than the first optix run, because the gpu run paid for
kernel setup and the cpu run did not. at production sample counts and resolutions the gpu wins. treat the 16 s as
"small cycles jobs are fine on a cpu box", not as a benchmark.

## which cpu box

| type          | use                                                                                                 |
| ------------- | --------------------------------------------------------------------------------------------------- |
| `t3.large`    | 2 vcpu, 8 gb. glb export, bake checks, tests, small conversions. used as a blender test box earlier |
| `c7a.2xlarge` | 8 vcpu, 16 gb. the measured box above. batch exports and small cycles renders                        |
| `c7a.16xlarge` spot | 64 vcpu. ran as a cpu batch box on the asl project. use it for wide cpu batches, not for eevee |
| graviton (`c7g`, `m7g`, `t4g`) | no. the blender linux builds used here are x86-64                                     |

## launch one

same script, the plain amazon linux 2023 image, on-demand:

```bash
MARKET=ondemand AMI_PARAM=/aws/service/ami-amazon-linux-latest/al2023-ami-kernel-default-x86_64 \
  provision/launch.sh <admin-profile> us-west-2 <subnet-id> <instance-profile-name> c7a.2xlarge blender-cpu
```

`user-data.sh` sees no `nvidia-smi`, renders one cycles cpu probe instead of the gpu probe and writes
`READY cpu ... cores=8`. `bin/blender-box run` drops `--gpu-backend vulkan` from `$BLENDER` on a box without a gpu.
