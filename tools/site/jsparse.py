"""Parse and evaluate the tree page's JavaScript from Python: Acorn (tools/site/vendor/acorn.js,
MIT, 8.14.0) running in V8 via mini-racer. No Node needed.
"""
from __future__ import annotations

import json
import re
from pathlib import Path

from py_mini_racer import MiniRacer

ACORN = Path(__file__).parent / "vendor" / "acorn.js"

_LIST_JS = r"""
function topStatements(src, iife) {
  const ast = acorn.parse(src, {ecmaVersion: "latest", sourceType: "script"});
  let body = ast.body;
  if (iife) {   // (() => { ... })();  ->  the arrow function's body
    const e = body[0].expression;
    body = (e.callee.body.body);
  }
  return JSON.stringify(body.map(s => {
    const o = {type: s.type, start: s.start, end: s.end};
    if (s.type === "VariableDeclaration" && s.declarations.length === 1) {
      const d = s.declarations[0];
      o.name = d.id.name; o.init = d.init ? [d.init.start, d.init.end] : null;
    } else if (s.type === "ExpressionStatement" && s.expression.type === "AssignmentExpression") {
      o.name = src.slice(s.expression.left.start, s.expression.left.end);
      o.init = [s.expression.right.start, s.expression.right.end];
    } else if (s.type === "FunctionDeclaration") {
      o.name = s.id.name;
    }
    return o;
  }));
}
"""

# Serialise values to JSON-able data: shared objects become {"$ref": path}, functions {"$js": source},
# Sets {"$set": [...]}.
_SER_JS = r"""
function makeSer(sharedNames) {
  const refs = new Map();
  for (const n of sharedNames) {
    const v = globalThis.__v[n];
    if (v && typeof v === "object") {
      refs.set(v, n);
      for (const k of Object.keys(v)) if (v[k] && typeof v[k] === "object" && !refs.has(v[k])) refs.set(v[k], n + "." + k);
    }
  }
  // skip > 0: write this level literally (a shared constant itself, and its direct entries)
  function ser(v, skip) {
    skip = skip || 0;
    if (v === null || typeof v !== "object" && typeof v !== "function") return v;
    if (typeof v === "function") return {"$js": v.toString()};
    if (skip <= 0 && refs.has(v)) return {"$ref": refs.get(v)};
    if (v instanceof Set) return {"$set": [...v].map(x => ser(x, skip - 1))};
    if (Array.isArray(v)) return v.map(x => ser(x, skip - 1));
    const o = {};
    for (const k of Object.keys(v)) if (v[k] !== undefined) o[k] = ser(v[k], skip - 1);
    return o;
  }
  return ser;
}
"""


class JS:
    """One V8 context. Statements are evaluated at global scope; each defined name is kept in __v."""

    def __init__(self):
        self.ctx = MiniRacer()
        self.ctx.eval(ACORN.read_text(encoding="utf-8"))
        self.ctx.eval(_LIST_JS + _SER_JS + "globalThis.__v = {};")

    def statements(self, src: str, iife: bool = False) -> list[dict]:
        self.ctx.eval("globalThis.__src = " + json.dumps(src) + ";")
        return json.loads(self.ctx.eval(f"topStatements(__src, {str(iife).lower()})"))

    def run(self, code: str, name: str | None) -> str | None:
        """Evaluate one statement; record the defined name. Returns an error message or None."""
        if name and "." not in name:
            code = re.sub(r"^\s*(?:const|let|var)\s+", "var ", code, count=1)   # keep it on the global object
        try:
            self.ctx.eval(code)
            if name and "." not in name:
                self.ctx.eval(f"__v[{json.dumps(name)}] = {name};")
            return None
        except Exception as e:  # noqa: BLE001 - DOM-dependent statements are expected to fail
            return str(e).splitlines()[0][:120]

    def export(self, names: list[str], shared: list[str]) -> dict:
        self.ctx.eval(f"globalThis.__ser = makeSer({json.dumps(shared)});")
        out = {}
        for n in names:
            skip = "2" if n in shared else "0"
            out[n] = json.loads(self.ctx.eval(
                f"JSON.stringify(__ser(__v[{json.dumps(n)}], {skip}), (k, v) => v)"))
        return out

    def close(self) -> None:
        try:
            self.ctx.close()
        except Exception:  # noqa: BLE001
            pass


def script_blocks(html: str) -> list[tuple[int, int]]:
    """(start, end) offsets of the contents of each inline <script>...</script>."""
    return [(m.start(1), m.end(1)) for m in re.finditer(r"<script>(.*?)</script>", html, re.S)]
