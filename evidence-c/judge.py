"""lane c bedrock judge. one row per frame per model in judgments.md."""
import base64
import json
import sys
import time

import boto3

REGION = "us-west-2"
PROFILE = "agent-bedrock"
LITE = "amazon.nova-lite-v1:0"
PRO = "us.amazon.nova-pro-v1:0"  # pro needs inference profile on converse

OUTCOME = """final outcome, in words (lane c, blenderdiplom snowflake):
- silhouette: six-arm radial snowflake, array count 6, arms carry
  side branching. hero cube gone from the frame or fully absorbed.
- hub: open. no white cube, no dark blob blocking the center.
- plate plus finish: boolean plate, bevel on, smooth shaded.
- surface: glass hero (ior 1.31) over dark blue world, or pale blue
  greeting-card shading. bokeh field behind the hero.
- light: readable flake, not a near-black frame."""

PROMPT = """You are judging a blender render against a written outcome description.
First describe the image technically in 3-5 short sentences covering:
geometry/silhouette, hub state (open or blocked), surface/material,
lighting/brightness, background.
Then give a verdict line, either VERDICT: PASS or VERDICT: FAIL.
PASS means: a six-arm radial snowflake is visibly readable AND the hub
is open (no white cube or dark blob blocking the center). Near-black
frames where no flake reads, or any frame with a cube/blob on the hub,
are FAIL.
Outcome description:
""" + OUTCOME


def judge(paths):
    session = boto3.Session(profile_name=PROFILE, region_name=REGION)
    client = session.client("bedrock-runtime", region_name=REGION)
    rows = []
    for path in paths:
        with open(path, "rb") as f:
            img = f.read()
        for model in (LITE, PRO):
            t0 = time.time()
            try:
                resp = client.converse(
                    modelId=model,
                    messages=[{
                        "role": "user",
                        "content": [
                            {"image": {"format": "webp",
                                       "source": {"bytes": img}}},
                            {"text": PROMPT},
                        ],
                    }],
                    inferenceConfig={"maxTokens": 600, "temperature": 0.0},
                )
                dt = time.time() - t0
                text = "".join(
                    b.get("text", "")
                    for b in resp["output"]["message"]["content"])
                usage = resp.get("usage", {})
                rows.append({
                    "frame": path, "model": model, "ok": True,
                    "text": text,
                    "inputTokens": usage.get("inputTokens"),
                    "outputTokens": usage.get("outputTokens"),
                    "latency": round(dt, 1),
                })
            except Exception as e:  # noqa: BLE001
                rows.append({
                    "frame": path, "model": model, "ok": False,
                    "error": f"{type(e).__name__}: {e}",
                    "latency": round(time.time() - t0, 1),
                })
            time.sleep(2)
    print(json.dumps(rows, indent=1))


if __name__ == "__main__":
    judge(sys.argv[1:])
