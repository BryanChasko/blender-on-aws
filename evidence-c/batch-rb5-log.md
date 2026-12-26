# batch rb5 log (lane c, bite after solidify)

date: 2026-12-26. machine: g6.xlarge, L4 optix.

## change
- script evidence-c/in/approach-c-rb5.py, copied from rb1: same
  DIFFERENCE bite size 0.8 at each flake center, Bite modifier moved
  after solidify so the difference bites a real solid. emission copies
  visible, cutters as rb1 left them. one variable moves this round.
- look bokeh, 2000 samples. instance time near 17 s. out
  approach-c-bokeh.png 869803 bytes.

## gate (code), verdict
- rb5: mean 0.1124, share 0.1283. rb1 baseline: 0.1164 / 0.1371.
- gate FAIL: darker than the family baseline still. share clears the
  0.01 floor, brightness does not.
- reverted the same round: rb1 stays the current script. no judges ran
  on rb5, no still published, never a verdict pass.
- evidence: evidence-c/approach-c-rb5.webp (7224 bytes, viewed locally).

## reading, gap
- pixel diff rb1 to rb5: mean absolute 2.49 per channel across the
  frame. the bite path evaluates now (variant slabs shift, one shows
  a fresh cut patch), but the hub block stands. the 0.8 span is
  dwarfed by the mass. bite span stays the suspect, wider span needed.
- next rb6 (last batch): branches from rb1, same post-solidify bite
  at span 1.6, opening most of the hub width.
