# batch rb2 log (lane c, variant cutter absorb)

date: 2026-12-26. machine: g6.xlarge, L4 optix.

## change
- script evidence-c/in/approach-c-rb2.py, copied from rb1: variant
  boolean cutters 2.0 to 0.12 at both stations. hero cutter stays
  0.12. one variable moves this round.
- look bokeh, 2000 samples. instance time 16 s. out
  approach-c-bokeh.png 885957 bytes.

## gate (code), verdict
- rb2: mean 0.0921, share 0.1152. rb1 baseline: 0.1164 / 0.1371.
- gate FAIL: darker than the family baseline still. share clears the
  0.01 floor, brightness does not.
- reverted the same round: rb1 stays the current script. no judges ran
  on rb2, no still published, never a verdict pass.
- evidence: evidence-c/approach-c-rb2.webp (9672 bytes, viewed locally).

## reading, gap
- the hub shows a hard pale cube once more, sharper than the soft mass
  rb1 showed. variant cutter shrink alone does not clear the hub.
- leading suspect now: full-size emission copies (bokeh-0, bokeh-1,
  bokeh-hero) stacked at hub plus variant stations, rendered as scene
  statics alongside their particle instances.
- next rb3: branches from rb1, hides the three emission source copies,
  keeps cutters as rb1 left them.
