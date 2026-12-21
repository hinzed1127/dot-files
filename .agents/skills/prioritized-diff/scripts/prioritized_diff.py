#!/usr/bin/env python3
"""Index raw unified Git patches and build a self-contained, coverage-checked review."""
import argparse
import base64
import hashlib
import html
import json
from pathlib import Path
import re
import sys

RANK = {"high": 0, "medium": 1, "low": 2}
HUNK = re.compile(rb"^@@ -[0-9]+(?:,[0-9]+)? \+[0-9]+(?:,[0-9]+)? @@")

def utf8(data):
    return data.decode("utf-8", errors="replace")

def partition(data):
    if not data:
        raise ValueError("Empty patch")
    # Split only on LF; keep exact bytes, including CR and final newline status.
    lines = data.splitlines(keepends=True) if b"\r" not in data else data.split(b"\n")
    if b"\r" in data:
        lines = [line + b"\n" for line in lines[:-1]] + ([lines[-1]] if lines[-1] else [])
    starts = [i for i, line in enumerate(lines) if line.startswith(b"diff --git ")]
    if not starts or starts[0] != 0:
        raise ValueError("Expected an unprefixed unified git diff (not git format-patch or combined diff)")
    units = []
    for n, (a, b) in enumerate(zip(starts, starts[1:] + [len(lines)]), 1):
        file_lines = lines[a:b]
        label = utf8(file_lines[0]).rstrip("\r\n")[len("diff --git "):]
        hunks = [i for i, line in enumerate(file_lines) if HUNK.match(line)]
        if not hunks:
            units.append((f"F{n:03}-META", label, "File metadata / non-text change", b"".join(file_lines)))
            continue
        for h, (start, end) in enumerate(zip(hunks, hunks[1:] + [len(file_lines)]), 1):
            header = utf8(file_lines[start]).rstrip("\r\n")
            # Include file-level metadata once, in the first hunk.
            units.append((f"F{n:03}-H{h:03}", label, header,
                          b"".join(file_lines[0 if h == 1 else start:end])))
    if b"".join(u[3] for u in units) != data:
        raise ValueError("Patch partition did not round-trip exactly")
    return units

def esc(text):
    return html.escape(text, quote=True)

def string(obj, key):
    v = obj.get(key)
    if not isinstance(v, str) or not v.strip():
        raise ValueError(f"Expected nonempty string for {key}")
    return v

def validate(plan, units):
    if not isinstance(plan, dict):
        raise ValueError("Plan must be an object")
    for key in ("title", "scope", "overview"):
        string(plan, key)
    limits = plan.get("limitations")
    if not isinstance(limits, list) or not all(isinstance(x, str) for x in limits):
        raise ValueError("limitations must be a list of strings")
    groups = plan.get("groups")
    if not isinstance(groups, list) or not groups:
        raise ValueError("groups must be a nonempty list")
    expected = {u[0] for u in units}
    seen = set()
    for g in groups:
        if not isinstance(g, dict) or g.get("priority") not in RANK:
            raise ValueError("Every group must have high, medium, or low priority")
        string(g, "title")
        string(g, "why")
        entries = g.get("units")
        if not isinstance(entries, list) or not entries:
            raise ValueError("Every group must have a nonempty units list")
        for item in entries:
            if not isinstance(item, dict):
                raise ValueError("Unit must be an object")
            uid = string(item, "id")
            string(item, "note")
            if uid not in expected:
                raise ValueError(f"Unknown unit {uid}")
            if uid in seen:
                raise ValueError(f"Duplicate unit {uid}")
            seen.add(uid)
    if expected - seen:
        raise ValueError("Missing units: " + ", ".join(sorted(expected - seen)))

    decisions = plan.get("review_decisions")
    minimum = min(2, len(units))
    maximum = min(3, len(units))
    if not isinstance(decisions, list) or not minimum <= len(decisions) <= maximum:
        count = str(minimum) if minimum == maximum else f"{minimum} to {maximum}"
        raise ValueError(f"review_decisions must contain {count} items")
    for decision in decisions:
        if not isinstance(decision, dict):
            raise ValueError("Each review decision must be an object")
        uid = string(decision, "id")
        if uid not in expected:
            raise ValueError(f"Review decision references unknown unit {uid}")
        for key in ("title", "evidence", "check"):
            string(decision, key)

def diff_html(data):
    rows = []
    for line in utf8(data).splitlines(keepends=True):
        typ = ("hunk" if line.startswith("@@") else
               "meta" if line.startswith(("diff --git ", "+++ ", "--- ", "index ")) else
               "add" if line.startswith("+") else "del" if line.startswith("-") else "ctx")
        rows.append(f'<span class="{typ}">{esc(line)}</span>')
    return "".join(rows)

CSS = """
:root{color-scheme:light dark;--bg:#f7f8fa;--panel:white;--ink:#1c2430;--muted:#546171;--border:#dce2e9;--hi:#a62c31;--med:#846008;--lo:#426551;--add:#e3f5e7;--del:#ffebec;--hunk:#e8efff}
@media(prefers-color-scheme:dark){:root{--bg:#13171d;--panel:#1d242e;--ink:#e8edf5;--muted:#abb7c8;--border:#384352;--hi:#ff9ea2;--med:#e8c16c;--lo:#99c8aa;--add:#153829;--del:#45272b;--hunk:#243555}}
*{box-sizing:border-box}body{margin:0;background:var(--bg);color:var(--ink);font:15px/1.55 system-ui,sans-serif}main{max-width:1120px;margin:0 auto;padding:36px 22px 80px}h1{font-size:32px;line-height:1.15;margin:8px 0}h2{font-size:21px;margin:32px 0 10px}h3{font-size:18px;margin:0}p{margin:8px 0 14px;white-space:pre-wrap}.muted{color:var(--muted);overflow-wrap:anywhere}.panel,article{background:var(--panel);border:1px solid var(--border);border-radius:12px;padding:20px;margin:12px 0}.high{border-left:4px solid var(--hi)}.medium{border-left:4px solid var(--med)}.low{border-left:4px solid var(--lo)}.tag{font-weight:700;font-size:13px;text-transform:uppercase;letter-spacing:.05em}.tag.high{color:var(--hi);border:0}.tag.medium{color:var(--med);border:0}.tag.low{color:var(--lo);border:0}details{border-top:1px solid var(--border);padding:12px 0}summary{cursor:pointer;font-weight:600;overflow-wrap:anywhere}summary small{font-weight:400;color:var(--muted)}pre{padding:14px;overflow:auto;border:1px solid var(--border);border-radius:8px;background:var(--panel);tab-size:4;font:12px/1.55 ui-monospace,SFMono-Regular,Consolas,monospace}pre span{display:block;white-space:pre;min-width:max-content}.add{background:var(--add)}.del{background:var(--del)}.hunk{background:var(--hunk)}.meta{color:var(--muted)}a{color:inherit;text-underline-offset:3px}button,.download{font:inherit;border:1px solid var(--border);border-radius:7px;padding:7px 11px;background:var(--panel);color:var(--ink);cursor:pointer;display:inline-block;text-decoration:none;margin-right:6px}.counts{display:flex;gap:16px;flex-wrap:wrap;margin:14px 0}.counts b{font-size:18px}.unit-id{font:12px ui-monospace,monospace;color:var(--muted)}nav a{margin-right:14px}footer{margin-top:26px;font-size:13px}
"""

def render(data, units, plan):
    validate(plan, units)
    lookup = {u[0]: u for u in units}
    groups = sorted(plan["groups"], key=lambda g: RANK[g["priority"]])
    counts = {p: sum(len(g["units"]) for g in groups if g["priority"] == p) for p in RANK}
    file_count = len({u[0].split("-")[0] for u in units})
    sha = hashlib.sha256(data).hexdigest()
    binary = base64.b64encode(data).decode("ascii")
    limits = list(plan["limitations"])
    try:
        data.decode("utf-8")
    except UnicodeDecodeError:
        limits.append("Some original patch bytes are not UTF-8. The display uses replacement characters; the patch download retains exact bytes.")
    out = [
        '<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">',
        '<title>' + esc(plan["title"]) + '</title><style>' + CSS + '</style></head><body><main>',
        '<header><h1>' + esc(plan["title"]) + '</h1><p class="muted">' + esc(plan["scope"]) + '</p></header>',
        '<section class="panel"><h2 style="margin-top:0">What changed</h2><p>' + esc(plan["overview"]) + '</p>',
        '<div class="counts">' + "".join(f'<span><b>{counts[p]}</b> {p}</span>' for p in RANK) +
        f'<span>{file_count} files · {len(units)} diff units</span></div>',
        '<nav>' + "".join(f'<a href="#{p}">{p.title()} priority</a>' for p in RANK if counts[p]) + '</nav>',
        '<p><button id="expand" type="button">Expand all diffs</button><button id="collapse" type="button">Collapse all diffs</button>',
        f'<a class="download" download="original.patch" href="data:application/octet-stream;base64,{binary}">Download original patch</a></p>',
        '<p class="muted">Priority is review value, not confirmed bug severity. Every captured unit is represented.</p></section>',
    ]
    out.append('<section class="panel" id="review-decisions"><h2 style="margin-top:0">Start here</h2><ol>')
    for decision in plan["review_decisions"]:
        out.append(
            f'<li><h3><a href="#{esc(decision["id"])}">{esc(decision["title"])}</a></h3>'
            f'<p><strong>What the diff shows</strong> {esc(decision["evidence"])}<br>'
            f'<strong>What to verify</strong> {esc(decision["check"])}</p></li>'
        )
    out.append('</ol></section>')
    if limits:
        out.append('<section class="panel"><h2 style="margin-top:0">Scope and limitations</h2><ul>' +
                   "".join("<li>" + esc(x) + "</li>" for x in limits) + '</ul></section>')
    for priority in RANK:
        subset = [g for g in groups if g["priority"] == priority]
        if not subset:
            continue
        out.append(f'<section id="{priority}"><h2>{priority.title()} priority <small>({counts[priority]} units)</small></h2>')
        for g in subset:
            out.append(f'<article class="{priority}"><h3>{esc(g["title"])}</h3><p>{esc(g["why"])}</p>')
            for item in g["units"]:
                uid, label, hunk, raw = lookup[item["id"]]
                opened = " open" if priority == "high" else ""
                out.append(f'<details class="diff-unit" id="{uid}"{opened}><summary>{esc(label)} <small>{esc(hunk)}</small> <span class="unit-id">{uid}</span></summary>'
                           f'<p><strong>Review focus:</strong> {esc(item["note"])}</p><pre><code>{diff_html(raw)}</code></pre></details>')
            out.append('</article>')
        out.append('</section>')
    out.append(f'<footer><p class="muted">Coverage: {len(units)}/{len(units)} captured units. Original patch SHA-256: {sha}</p></footer>'
               '<script>document.getElementById("expand").onclick=()=>document.querySelectorAll(".diff-unit").forEach(x=>x.open=true);'
               'document.getElementById("collapse").onclick=()=>document.querySelectorAll(".diff-unit").forEach(x=>x.open=false);'
               'document.querySelectorAll("#review-decisions a").forEach(link=>link.addEventListener("click",()=>{'
               'document.getElementById(link.hash.slice(1)).open=true;}));</script></main></body></html>')
    return "".join(out)

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    for cmd in ("index", "render"):
        sub = commands.add_parser(cmd)
        sub.add_argument("--patch", required=True, type=Path)
        sub.add_argument("--out", required=True, type=Path)
        if cmd == "render":
            sub.add_argument("--plan", required=True, type=Path)
    args = parser.parse_args()
    if args.out.resolve() == args.patch.resolve() or (
        args.command == "render" and args.out.resolve() == args.plan.resolve()
    ):
        parser.error("Output must not overwrite an input")
    try:
        data = args.patch.read_bytes()
        units = partition(data)
        if args.command == "index":
            result = {"sha256": hashlib.sha256(data).hexdigest(),
                      "file_count": len({u[0].split("-")[0] for u in units}),
                      "units": [{"id": uid, "file": file, "hunk": hunk, "text": utf8(raw)}
                                for uid, file, hunk, raw in units]}
            args.out.write_text(json.dumps(result, ensure_ascii=True, indent=2), encoding="utf-8")
        else:
            plan = json.loads(args.plan.read_text(encoding="utf-8"))
            args.out.write_text(render(data, units, plan), encoding="utf-8")
        print(f"{len(units)} units; wrote {args.out}")
    except (ValueError, TypeError, OSError) as exc:
        parser.exit(1, f"Error: {exc}\n")

if __name__ == "__main__":
    main()
