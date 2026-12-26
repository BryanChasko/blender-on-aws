# lane c bedrock judgments (hub-until-cube-leaves lane)

date: 2026-12-26. region us-west-2, profile agent-bedrock (account 170473530355).
method: boto3 bedrock-runtime converse, image bytes plus a prompt asking for a
technical description (geometry, hub state, surface, lighting, background) then
VERDICT: PASS or VERDICT: FAIL against the lane c outcome, in words: six-arm
radial snowflake, arms carry side branching, hub open with no white cube or
dark blob, boolean plate with bevel, glass hero over dark blue world.
frames below are 800 px webp stills from
https://bryanchasko.com/media/blog/blender-on-aws/.

model routing note: amazon.nova-pro-v1:0 with on-demand throughput is rejected
by converse (ValidationException, use an inference profile), so the pro lane ran
through the us.amazon.nova-pro-v1:0 inference profile with the same prompt and
the same image. the lite lane ran on the model id directly.

rates (aws price list api, AmazonBedrock, regionCode us-west-2, on-demand
standard, per 1k tokens; lane a pulled these 2026-12-26, reused here):
- USW2-NovaLite-input-tokens 0.00006 usd (0.06 per 1m)
- USW2-NovaLite-output-tokens 0.00024 usd (0.24 per 1m)
- USW2-NovaPro-input-tokens 0.0008 usd (0.80 per 1m)
- USW2-NovaPro-output-tokens 0.0032 usd (0.0032 per 1m)

| frame | model | verdict | one-line description | in tok | out tok | latency s | cost usd |
| --- | --- | --- | --- | --- | --- | --- | --- |
| rb1 | amazon.nova-lite-v1:0 | PASS | six-arm glass flake, open hub, dark blue field | 975 | 104 | 7.2 | 0.000083 |
| rb1 | amazon.nova-pro-v1:0 | PASS | six arms with side branching, beveled glass, hub open | 975 | 102 | 1.2 | 0.001106 |

judge cost total: about 0.0012 usd (lite about 0.0001, pro about 0.0011).

reading: both models pass rb1 against the written outcome (cube gone, hub
reads open, six glass arms). ground-truth note from the lane: the frame still
carries a dense pale center stack, pale variant slabs at the frame edges, and
no visible bokeh field, so the batch verdict stays FAIL against the target
sheet (finished dark bokeh snowstorm). next batch absorbs the variant cutters.
