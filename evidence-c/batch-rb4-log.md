# batch rb4 log (lane c, difference bite)

date: 2026-12-26. machine: g6.xlarge, L4 optix.

## change
- script evidence-c/in/approach-c-rb4.py, copied from rb1: a DIFFERENCE
  bite cube size 0.8 at each flake center, new Bite modifier after the
  UNION boolean, before mirror. emission copies visible, cutters as
  rb1 left them. one variable moves this round.
- look bokeh, 2000 samples. instance time longer (boolean solver
  crawl), out approach-c-bokeh.png 896136 bytes.

## gate (code), verdict
- rb4: mean 0.1155, share 0.1367. rb1 baseline: 0.1164 / 0.1371.
- gate FAIL: darker than the family baseline still. share clears the
  0.01 floor, brightness does not.
- reverted the same round: rb1 stays the current script. no judges ran
  on rb4, no still published, never a verdict pass.
- evidence: evidence-c/approach-c-rb4.webp (9574 bytes, viewed locally).

## reading, gap
- pixel diff rb1 to rb4: mean absolute 0.6 per channel, render noise
  level. the bite changed nothing visible. reading: the plate has no
  thickness at boolean time (solidify comes later), so the flat-plate
  difference finds nothing to remove.
- next rb5: branches from rb1, moves the bite after solidify (bites a
  real solid), same size 0.8.
