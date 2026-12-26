# lane c frames

family branch agent/20261226-lane-c. stills versioned at
https://bryanchasko.com/media/blog/blender-on-aws/approach-c-rb<N>.webp.
progress strip at .../approach-c-progress.webp.

| frame | still | gate (mean / share) | lite | pro | batch verdict |
| --- | --- | --- | --- | --- | --- |
| rb1 | approach-c-rb1.webp (9500 bytes, curl 200, download byte-identical) | 0.1164 / 0.1371, pass: brighter than fix4 0.0417 / 0.0321, share above 0.01 floor | PASS | PASS | FAIL: hub cube gone, glass arms read; center still dense, variant slabs at edges, no bokeh field |
| rb2 | evidence only, reverted, no s3 | 0.0921 / 0.1152, gate FAIL: darker than rb1 0.1164 | - | - | GATE FAIL: variant cutter absorb darkened the frame, hub cube returned; script reverted to rb1 |
| rb3 | evidence only, reverted, no s3 | 0.0395 / 0.0351, gate FAIL: darker than rb1 0.1164 | - | - | GATE FAIL: hidden emission copies took the brightness; bare hub shows hard gray plate-stacked block; reverted to rb1 |
| rb4 | evidence only, reverted, no s3 | 0.1155 / 0.1367, gate FAIL: darker than rb1 0.1164 | - | - | GATE FAIL: bite no-op (pixel diff 0.6), flat plate has nothing to remove pre-solidify; reverted to rb1 |
| rb5 | evidence only, reverted, no s3 | 0.1124 / 0.1283, gate FAIL: darker than rb1 0.1164 | - | - | GATE FAIL: bite evaluates (diff 2.49) but hub stands, 0.8 span dwarfed; reverted to rb1 |
| rb6 | evidence only, reverted, no s3 | 0.1115 / 0.1241, gate FAIL: darker than rb1 0.1164 | - | - | GATE FAIL: 1.6 span shifts pixels (diff 2.069) but hub mass stands; batch cap spent (6 of 6); reverted to rb1 |
