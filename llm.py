"""One `claude -p` call: returns text, token counts, cost and wall time."""
import json
import re
import subprocess
import time


class Refused(RuntimeError):
    """The model stopped with stop_reason=refusal."""


class UsageLimit(RuntimeError):
    """Usage / rate limit reached: stop the whole run and resume later."""


def call(system_prompt, text, model):
    cmd = ["claude", "-p", "--model", model, "--system-prompt", system_prompt,
           "--output-format", "json", "--tools", "", "--no-session-persistence"]
    t0 = time.time()
    p = subprocess.run(cmd, input=text, capture_output=True, text=True,
                       encoding="utf-8", timeout=300)
    secs = time.time() - t0
    if p.returncode != 0:
        if '"stop_reason":"refusal"' in p.stdout:
            raise Refused(p.stdout[:300])
        if re.search(r"usage limit|limit reached|rate.?limit|quota|credit balance|resets? at",
                     p.stdout + p.stderr, re.I):
            raise UsageLimit((p.stderr or p.stdout)[:300])
        raise RuntimeError(f"claude failed ({p.returncode}): {p.stderr[:300]}{p.stdout[:300]}")
    d = json.loads(p.stdout)
    u = d.get("usage", {})
    tin = sum(u.get(k, 0) or 0 for k in
              ("input_tokens", "cache_creation_input_tokens", "cache_read_input_tokens"))
    return {"text": (d.get("result") or "").strip(), "in": tin,
            "out": u.get("output_tokens", 0) or 0,
            "cost": d.get("total_cost_usd", 0) or 0, "secs": secs}
