# cpu instances

an instance without a gpu is fine for blender work that never opens the gpu renderer: exporting clips, baking,
checking animation, running python tests, converting gltf to glb, running cycles on the cpu. a cpu instance is the
wrong choice for eevee or workbench.

## eevee, cycles, same file

the blender studio character rain (`rain/v4`, 18 visible meshes), a 600x720 test animation, blender 5.2.5, 2026-12-13.

| instance                                     | eevee                                   | cycles, 64 samples                   |
| --------------------------------------- | --------------------------------------- | ------------------------------------ |
| `g5.2xlarge` (a10g), vulkan             | 24 frames in 23 s, file load included   | 4 frames in 25 s on optix, first-run kernel setup included |
| `c7a.2xlarge` (8 amd epyc cores), no gpu | 4 frames in 676 s, about 170 s a frame  | 4 frames in 16 s on the cpu          |

eevee on the cpu instance is about 170 times slower per frame. with no gpu, blender opens an egl context on mesa's
software renderer, logs `EGL_BAD_MATCH`, then renders anyway. nothing fails.

cycles at 64 samples on 600x720 is faster on 8 cpu cores than a first optix run, because the gpu run pays for
kernel setup. at production sample counts, resolutions, the gpu wins. treat the 16 s as
"small cycles jobs are fine on a cpu instance", not as a benchmark.

## which cpu instance

| type          | use                                                                                                 |
| ------------- | --------------------------------------------------------------------------------------------------- |
| `t3.large`    | 2 vcpu, 8 gb. glb export, bake checks, tests, small conversions.                         |
| `c7a.2xlarge` | 8 vcpu, 16 gb. the measured instance above. batch exports, small cycles renders                        |
| `c7a.16xlarge` spot | 64 vcpu. wide cpu batches, such as glb exports across a whole sign set. not for eevee |
| graviton (`c7g`, `m7g`, `t4g`) | no. the blender linux builds used here are x86-64                                     |

## launch one

same script, the plain amazon linux 2023 image, on-demand:

```bash
MARKET=ondemand AMI_PARAM=/aws/service/ami-amazon-linux-latest/al2023-ami-kernel-default-x86_64 \
  provision/launch.sh <admin-profile> us-west-2 <subnet-id> <instance-profile-name> c7a.2xlarge blender-cpu
```

`user-data.sh` sees no `nvidia-smi`. the same script renders one cycles cpu probe instead of the gpu probe, then writes
`READY cpu ... cores=8`. `bin/blender-ec2 run` drops `--gpu-backend vulkan` from `$BLENDER` on an instance without a gpu.
