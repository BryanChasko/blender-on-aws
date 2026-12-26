# batch rb6 log (lane c, wide bite span, last batch)

date: 2026-12-26. machine: g6.xlarge, L4 optix.

## change
- script evidence-c/in/approach-c-rb6.py, copied from rb1: same
  post-solidify DIFFERENCE bite at span 1.6 at each flake center.
  emission copies visible, cutters as rb1 left them. one variable
  moves this round.
- look bokeh, 2000 samples. out approach-c-bokeh.png 851747 bytes.

## gate (code), verdict
- rb6: mean 0.1115, share 0.1241. rb1 baseline: 0.1164 / 0.1371.
- gate FAIL: darker than the family baseline still. share clears the
  0.01 floor, brightness does not.
- reverted the same round: rb1 stays the current script. no judges ran
  on rb6, no still published, never a verdict pass.
- evidence: evidence-c/approach-c-rb6.webp (6094 bytes, viewed locally).

## reading, gap
- the 1.6 span shifts pixels across the frame (mean diff 2.069 to
  rb1) but the hub mass stands. a mass this wide resists bites placed
  at flake centers, so the frame reads as unbitten geometry or solver
  refusal, not plate overlap.
- next lane work (past the batch cap): rebuild the seg as a narrow
  arm ribbon (suspect one revisited), then emission plus fstop.

## machine state
- the instance stays running: no pass-claim, no named blocker, stop
  trigger not met. next lane resumes here.
