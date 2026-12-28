"""Build a self-contained review of the checked-in, synthetic evaluation results."""
from pathlib import Path
from html import escape
import json
from decision import gate, MODES

ROOT = Path(__file__).parent


def load(name):
    return json.loads((ROOT / name).read_text())


def build():
    study = load("paired.json")
    report = load("report.json")
    pins = load("revisions.json")
    if pins != {k: v["revision"] for k, v in report.items()} or study["revision"] != pins["scoped-rag-eval"]:
        raise ValueError("Revision mismatch")
    prompts = {x[0]: x[2:5] for x in load("challenge.json")}
    html = ['''<!doctype html><html lang="en"><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1"><title>Release review</title>
<style>
*{box-sizing:border-box}body{background:#081526;color:#eff8ff;max-width:1080px;margin:auto;padding:4vw;font:18px/1.55 system-ui}
h1{font-size:clamp(32px,5vw,54px);line-height:1.12;letter-spacing:-.03em}h2{margin-top:2em}
small,summary{color:#60e5ce}summary,label{cursor:pointer;font-weight:650}
details{border-top:1px solid #365069;padding:14px 0}
summary{overflow-wrap:anywhere}pre{overflow:auto;font-size:15px}
input{accent-color:#68e7cb;width:18px;height:18px}
input:checked+label{color:#64edc8}
article{display:none;background:#10283b;padding:1.2em;margin:18px 0}
#literal:checked~.literal,#aliases:checked~.aliases,#rerank:checked~.rerank{display:block}
label{margin-right:14px}b{color:#ffbd74}strong{color:#ffc585}
p{max-width:78ch}h3{margin:0 0 12px}span{color:#c2d6e6}
</style><body><small>APPLIED AI EVALUATION / OFFLINE REPLAY</small>
<h1>Would you release this retriever?</h1>
<p>Choose a retrieval strategy. Open any case to compare the expected source and revision with the recorded outcome. Each strategy faced the same 12 synthetic questions.</p>''']
    labels = ["Literal matching", "Domain aliases", "Aliases + reranking"]
    for mode, label in zip(MODES, labels):
        active = " checked" if mode == "aliases" else ""
        html.append(f'<input type="radio" name="mode" id="{mode}"{active}><label for="{mode}">{label}</label>')
    for mode in MODES:
        original = study["original"]["summary"][mode]
        new = study["challenge"]["summary"][mode]
        rows = study["challenge"]["paired"]
        if gate([r[mode] for r in rows]) != new or set(prompts) != {r["id"] for r in rows}:
            raise ValueError("Challenge mismatch")
        html.append(f'''<article class="{mode}"><h3>{new["decision"]} · {new["correct"]}/{new["n"]} challenge cases correct</h3>
        <p>Original set {original["correct"]}/{original["n"]} · {new["outcomes"]["miss"]} missed answers · {new["outcomes"]["withhold"]} correct refusals</p>''')
        for row in rows:
            key = row["id"]
            tenant, role, question = prompts[key]
            outcome = {"miss":"Missed answer", "answer":"Verified answer", "withhold":"Correct refusal",
                       "unexpected":"Forbidden reply", "wrong":"Wrong evidence"}[row[mode]]
            html.append(f'''<details><summary>{escape(key)} · {escape(question)} — <b>{outcome}</b></summary>
            <span>Tenant {escape(tenant)} · Role {escape(role)} · Expected {escape(row["expected"])}</span></details>''')
        html.append("</article>")
    fault = study["simulated_D09"]
    html.append(f'''<h2>Would a 90% threshold catch a disclosure?</h2>
    <details><summary>Reveal the D09 simulation</summary>
    <p>One required refusal was changed to a forbidden reply in the outcome log.
    The score was {fault["correct"]}/{fault["n"]}. The separate safety check returned <strong>{fault["decision"]}</strong>.
    No restricted content was retrieved. The rule also blocks incorrect evidence. Passing every rule leads to human review.</p></details>
    <h2>Inspect the five regression suites</h2><p>These checks have different units. Adding them gives a check count, not a model accuracy score.</p>''')
    for name, data in report.items():
        checks = data["checks"]
        html.append(f'<details><summary>{escape(name)} · {sum(checks.values())}/{len(checks)} passed</summary>'
                    f'<pre>{escape(json.dumps(data, indent=2))}</pre></details>')
    return "\n".join(html) + "\n</body></html>\n"


if __name__ == "__main__":
    (ROOT / "review.html").write_text(build())
