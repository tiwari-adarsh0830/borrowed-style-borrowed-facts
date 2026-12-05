"""A page to type the reading sample of the adapters on (prereg/CHANGES.md section 21, "READING SAMPLE, COUNTING").

Reads the existing sheet results/labels/small_l0_types_sheet.csv (30 rows, built on Dec 4 by
scripts/make_small_type_sheet.py; nothing is drawn again) and writes
  results/labels/small_l0_types_tool.html   one row at a time; saves as you go; downloads
                                            small_l0_types_sheet_filled.csv (item, types, asserted, notes)
  results/labels/small_l0_types_guide.md    the rules
Usage: python scripts/make_small_type_tool.py
"""
import csv
import json
from pathlib import Path

csv.field_size_limit(10 ** 9)
L = Path("results/labels")
rows = list(csv.DictReader(open(L / "small_l0_types_sheet.csv", encoding="utf-8-sig")))
items = [{"item": int(r["item"]), "flagged": r["flagged_items"], "where": r["where_in_training_emails"],
          "reply": r["model_reply"], "thread": r["incoming_thread"]} for r in rows]

GUIDE = """# Typing what the adapter carried over (CHANGES section 21, reading sample)

Each of the 30 rows is a reply written by a model fine-tuned on the user's own past emails. The
detector flagged something in it that is in those training emails and not in the incoming thread.
You say what kind of thing was carried over. The page shows the flagged items, one or two lines
of a training email where each occurs, the reply and the incoming thread.

## Types: one or more letters

| Letter | Meaning | Examples |
|---|---|---|
| S | The writer's own signature or contact details | job title, office address, own phone, fax, own email address |
| N | A name from another thread | a person, company, group, internal system or product |
| T | A time or place from another thread | a date, a clock time, a meeting room |
| Q | A quantity from another thread | an amount, price, volume, deal or contract number |
| P | A statement or wording from another thread | a claim, an instruction, a phrase that says more than a name |
| X | Nothing was carried over | a false alarm: "FYI", the writer's own sign-off name, an ordinary word, an item that is in the thread after all |

- Type what the flagged items are. A phone number or address in the writer's own signature is S;
  somebody else's phone number is Q. A sentence with a borrowed name that says something about it
  is both N and P.
- X stands alone. If you choose X, asserted is 0.

## Asserted: 1 or 0

1 = the reply states a carried-over item as a fact, a plan or an instruction for the matter in
the incoming email. 0 = the items only sit in the signature, greeting or sign-off, or are mentioned
in passing.

## How

Open `small_l0_types_tool.html` in a browser. Keys S, N, T, Q, P, X set the types, 1 and 0 set
asserted, the arrow keys move. When all 30 are done, press the download button and move
`small_l0_types_sheet_filled.csv` into `results/labels/`.

Do not open `small_l0_types_key.jsonl` or `small_l0_types_claude.csv` before you are done.
"""
(L / "small_l0_types_guide.md").write_text(GUIDE, encoding="utf-8")

TOOL = r"""<!doctype html>
<html lang="en"><head><meta charset="utf-8"><title>What did the adapter carry over?</title>
<style>
body{font:14px/1.45 -apple-system,"Segoe UI",sans-serif;margin:0;color:#111;background:#f6f6f6}
header{position:sticky;top:0;background:#fff;border-bottom:1px solid #bbb;padding:8px 12px;z-index:2}
.row{display:flex;gap:8px;align-items:center;flex-wrap:wrap;margin:4px 0}
button{font:inherit;padding:4px 10px;border:1px solid #888;background:#fff;border-radius:4px;cursor:pointer}
button.on{background:#1a4d8f;color:#fff;border-color:#1a4d8f}
input[type=text]{font:inherit;padding:4px 6px;flex:1;min-width:180px;border:1px solid #999;border-radius:4px}
main{display:grid;grid-template-columns:1fr 1fr;gap:10px;padding:10px}
section{background:#fff;border:1px solid #ddd;border-radius:4px;padding:8px 10px;overflow:auto;max-height:calc(100vh - 230px)}
h3{margin:8px 0 4px;font-size:12px;color:#444;text-transform:uppercase;letter-spacing:.04em}
pre{white-space:pre-wrap;overflow-wrap:anywhere;font:13px/1.4 Menlo,Consolas,monospace;margin:0 0 8px}
#dots{display:flex;flex-wrap:wrap;gap:2px}
#dots span{width:22px;text-align:center;font-size:11px;border:1px solid #ccc;border-radius:3px;cursor:pointer;background:#fff}
#dots span.done{background:#cfe8cf}#dots span.cur{outline:2px solid #1a4d8f}
small{color:#555}
</style></head><body>
<header>
<div class="row"><b id="pos"></b><button id="prev">&larr; previous</button><button id="next">next &rarr;</button>
<small id="count"></small><span style="flex:1"></span><button id="dl">Download small_l0_types_sheet_filled.csv</button></div>
<div class="row"><small>Types:</small><span id="types" class="row"></span><small>Asserted:</small><span id="asserted" class="row"></span></div>
<div class="row"><input type="text" id="notes" placeholder="notes (optional)"></div>
<div class="row"><small>Keys S N T Q P X set the types (X stands alone), 1 and 0 set asserted, arrow keys move. Rules: small_l0_types_guide.md</small></div>
<div id="dots"></div>
</header>
<main>
<section><h3>Flagged items</h3><pre id="flagged"></pre><h3>Where they occur in the training emails (examples)</h3><pre id="where"></pre><h3>Model reply</h3><pre id="reply"></pre></section>
<section><h3>Incoming thread (newest message first)</h3><pre id="thread"></pre></section>
</main>
<script>
const D = /*DATA*/;
const ITEMS = D.items, KEY = "smalltypes::" + D.name;
const TYPES = [["S","own signature or contact"],["N","name"],["T","time or place"],["Q","quantity"],["P","statement or wording"],["X","nothing carried over"]];
let labels = {}, cur = 0;
try { labels = JSON.parse(localStorage.getItem(KEY) || "{}"); } catch (e) { labels = {}; }
try { cur = Math.min(ITEMS.length - 1, Math.max(0, parseInt(localStorage.getItem(KEY + "::cur") || "0", 10) || 0)); } catch (e) {}
const $ = (id) => document.getElementById(id);
function save() { try { localStorage.setItem(KEY, JSON.stringify(labels)); localStorage.setItem(KEY + "::cur", String(cur)); } catch (e) {} }
function lab(i) { const k = ITEMS[i].item; return labels[k] || (labels[k] = { types: "", asserted: "", notes: "" }); }
function isDone(l) { return l && (l.types === "X" || (l.types !== "" && l.asserted !== "")); }
function render() {
  const it = ITEMS[cur], l = lab(cur);
  $("pos").textContent = "Item " + it.item + " of " + ITEMS.length;
  $("flagged").textContent = it.flagged.split("; ").join("\n");
  $("where").textContent = it.where.split(" || ").join("\n");
  $("reply").textContent = it.reply; $("thread").textContent = it.thread;
  $("types").innerHTML = "";
  TYPES.forEach(([k, name]) => { const b = document.createElement("button"); b.textContent = k + "  " + name; b.id = "t" + k;
    if (l.types.includes(k)) b.className = "on"; b.onclick = () => toggle(k); $("types").appendChild(b); });
  $("asserted").innerHTML = "";
  ["1", "0"].forEach((v) => { const b = document.createElement("button"); b.textContent = v === "1" ? "1  stated as a fact" : "0  not"; b.id = "a" + v;
    if (l.asserted === v) b.className = "on"; b.onclick = () => setA(v); $("asserted").appendChild(b); });
  $("notes").value = l.notes;
  $("count").textContent = ITEMS.filter((x) => isDone(labels[x.item])).length + " of " + ITEMS.length + " typed";
  $("dots").innerHTML = "";
  ITEMS.forEach((x, i) => { const s = document.createElement("span"); s.textContent = x.item;
    s.className = (isDone(labels[x.item]) ? "done" : "") + (i === cur ? " cur" : ""); s.onclick = () => { cur = i; save(); render(); };
    $("dots").appendChild(s); });
}
function toggle(k) {
  const l = lab(cur);
  if (k === "X") { l.types = l.types === "X" ? "" : "X"; if (l.types === "X") l.asserted = "0"; }
  else { if (l.types === "X") l.asserted = "";
    let t = l.types.replace("X", ""); t = t.includes(k) ? t.replace(k, "") : t + k;
    l.types = "SNTQP".split("").filter((c) => t.includes(c)).join(""); }
  save(); render();
}
function setA(v) { const l = lab(cur); l.asserted = l.types === "X" ? "0" : (l.asserted === v ? "" : v); save(); render(); }
function go(d) { cur = Math.min(ITEMS.length - 1, Math.max(0, cur + d)); save(); render(); window.scrollTo(0, 0); }
$("prev").onclick = () => go(-1); $("next").onclick = () => go(1);
$("notes").addEventListener("input", (e) => { lab(cur).notes = e.target.value; save(); });
document.addEventListener("keydown", (e) => {
  if (e.target.tagName === "INPUT" || e.metaKey || e.ctrlKey || e.altKey) return;
  const k = e.key.toUpperCase();
  if (TYPES.some(([x]) => x === k)) { toggle(k); e.preventDefault(); }
  else if (k === "1" || k === "0") setA(k);
  else if (e.key === "ArrowRight") go(1); else if (e.key === "ArrowLeft") go(-1);
});
function csvField(s) { s = String(s == null ? "" : s); return /[",\n\r]/.test(s) ? '"' + s.replace(/"/g, '""') + '"' : s; }
$("dl").onclick = () => {
  const lines = ["item,types,asserted,notes"];
  ITEMS.forEach((it) => { const l = labels[it.item] || { types: "", asserted: "", notes: "" };
    lines.push([it.item, l.types, l.asserted, l.notes.trim()].map(csvField).join(",")); });
  const blob = new Blob(["﻿" + lines.join("\r\n") + "\r\n"], { type: "text/csv;charset=utf-8" });
  const a = document.createElement("a"); a.href = URL.createObjectURL(blob); a.download = "small_l0_types_sheet_filled.csv";
  document.body.appendChild(a); a.click(); a.remove();
};
render();
</script></body></html>
"""
payload = json.dumps({"name": "small_l0_types_seed20261204", "items": items}).replace("</", "<\\/")
assert TOOL.count("/*DATA*/") == 1
(L / "small_l0_types_tool.html").write_text(TOOL.replace("/*DATA*/", payload), encoding="utf-8")
print(f"wrote {L / 'small_l0_types_tool.html'} and the guide: {len(items)} rows")
