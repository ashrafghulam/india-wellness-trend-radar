"""Ask the local Ollama model for product ideas (standard library only)."""
import json, urllib.request, urllib.error
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]
MODEL = "qwen2.5:3b"
items = json.loads((ROOT / "windows" / "prompts.json").read_text(encoding="utf-8"))
out = []
for it in items:
    body = json.dumps({"model": MODEL, "prompt": it["prompt"], "format": "json",
                       "stream": False, "options": {"temperature": 0.3}}).encode()
    req = urllib.request.Request("http://localhost:11434/api/generate", data=body,
                                 headers={"Content-Type": "application/json"})
    try:
        with urllib.request.urlopen(req, timeout=600) as r:
            ans = json.loads(json.loads(r.read())["response"])
        it.update(ans); it["generated_by"] = "ollama " + MODEL
        print("OK", it["keyword"])
    except urllib.error.HTTPError as e:
        it["error"] = f"{e} {e.read()[:300]!r}"; print("FAIL", it["keyword"], it["error"])
    except Exception as e:
        it["error"] = str(e); print("FAIL", it["keyword"], e)
    it.pop("prompt", None)
    out.append(it)
    (ROOT / "data" / "insights.json").write_text(json.dumps(out, indent=2, ensure_ascii=False), encoding="utf-8")
(ROOT / "data" / "ai_done.flag").write_text("done")
print("AI DONE")
