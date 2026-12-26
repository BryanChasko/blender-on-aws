# batch rb3 log (lane c, emission statics hidden)

date: 2026-12-26. machine: g6.xlarge, L4 optix.

## change
- script evidence-c/in/approach-c-rb3.py, copied from rb1: the three
  full-size emission source copies (bokeh-0, bokeh-1, bokeh-hero) hide
  from render plus viewport. cutters stay as rb1 left them (hero
  0.12, variants 2.0). one variable moves this round.
- look bokeh, 2000 samples. instance time 13 s. out
  approach-c-bokeh.png 759433 bytes.

## gate (code), verdict
- rb3: mean 0.0395, share 0.0351. rb1 baseline: 0.1164 / 0.1371.
- gate FAIL: darker than the family baseline still. share clears the
  0.01 floor, brightness does not.
- reverted the same round: rb1 stays the current script. no judges ran
  on rb3, no still published, never a verdict pass.
- evidence: evidence-c/approach-c-rb3.webp (2404 bytes, viewed locally).

## reading, gap
- the hidden copies took most brightness with them. the bare hub now
  shows a hard gray block, near the fix4 white cube in shape. the hero
  cutter (0.12) cannot explain a block this size. new reading: the seg
  plates overlap almost whole at the hub (six rotated copies of a
  near-full plate), solidified plus beveled into a block. the white
  cube of fix4 was cutter plus plate stack; the rb1 soft mass was the
  same stack under emission cover.
- next rb4: branches from rb1, adds a DIFFERENCE bite at each flake
  center (suspect two, bite span), emission copies visible once more.
