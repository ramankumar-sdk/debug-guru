import ast, os, sqlite3, time
from flask import Flask, request, jsonify

DB = os.environ.get("DB", "guru.db")
app = Flask(__name__, static_folder="static", static_url_path="")
HITS = {}

# pattern: (concept, English hints L1-L4, Hinglish hints L1-L4)
H = {
 "indent": ("Indentation",
  ["What decides which lines sit inside a block?", "Look at line {l}: its indentation.", "Align the indentation with the block it belongs to (4 spaces).", "Indent every line of the body by the same 4 spaces under its header."],
  ["Kaun si lines ek block ke andar hoti hain, kaise pata chalta hai?", "Line {l} ki indentation dekho.", "Indentation ko apne block ke saath match karo (4 spaces).", "Header ke neeche body ki har line ko 4 spaces andar karo."]),
 "colon": ("Syntax: colon",
  ["What does Python expect at the end of an if/for/def header?", "Check the end of line {l}.", "Headers like if/for/while/def must end with a colon.", "Add ':' at the end of the header on line {l}."],
  ["if/for/def header ke end mein Python kya expect karta hai?", "Line {l} ka end dekho.", "if/for/while/def header ke end mein colon lagta hai.", "Line {l} ke end mein ':' laga do."]),
 "syntax": ("Syntax",
  ["Read the error line slowly. What looks incomplete?", "The problem is near line {l}.", "Check brackets, quotes and operators on that line.", "Fix the broken syntax on line {l}, then run again."],
  ["Error wali line dhyan se padho. Kya adhoora lag raha hai?", "Problem line {l} ke aaspaas hai.", "Us line ke brackets, quotes aur operators check karo.", "Line {l} ka syntax theek karo, phir run karo."]),
 "offbyone": ("Loops: off-by-one",
  ["On the last iteration, what index does the loop reach?", "Look at the range(...) on line {l}.", "Valid indexes are 0 to len-1; range(len(x)+1) goes one too far.", "Use range(len(x)) instead of range(len(x)+1)."],
  ["Last iteration mein loop kaun sa index touch karta hai?", "Line {l} ka range(...) dekho.", "Valid index 0 se len-1 tak hote hain; range(len(x)+1) ek zyada jata hai.", "range(len(x)+1) ki jagah range(len(x)) likho."]),
 "infloop": ("Loops: termination",
  ["What makes this loop stop?", "Look at the while on line {l}.", "A while True loop needs a break or a changing condition.", "Add a condition that changes, or a break, inside the loop."],
  ["Ye loop kab rukega?", "Line {l} ka while dekho.", "while True loop mein break ya badalti condition chahiye.", "Loop ke andar break ya badalti condition daalo."]),
 "mutdefault": ("Functions: default arguments",
  ["Is the default value created once or on every call?", "Look at the parameters on line {l}.", "A list/dict default is shared between calls. Use None instead.", "Use def f(x=None): if x is None: x = []"],
  ["Default value ek baar banti hai ya har call pe?", "Line {l} ke parameters dekho.", "List/dict default saari calls mein share hoti hai. None use karo.", "def f(x=None): if x is None: x = [] likho."]),
}

def analyse(code):
    try:
        tree = ast.parse(code)  # parse only, never execute
    except SyntaxError as e:
        m = (e.msg or "").lower()
        k = "indent" if "indent" in m else "colon" if "':'" in m else "syntax"
        return [(k, e.lineno or 1)]
    out = []
    for n in ast.walk(tree):
        if isinstance(n, ast.For) and isinstance(n.iter, ast.Call) and getattr(n.iter.func, "id", "") == "range" \
           and any(isinstance(a, ast.BinOp) and isinstance(a.op, ast.Add) and isinstance(a.left, ast.Call)
                   and getattr(a.left.func, "id", "") == "len" for a in n.iter.args):
            out.append(("offbyone", n.lineno))
        if isinstance(n, ast.While) and isinstance(n.test, ast.Constant) and n.test.value is True \
           and not any(isinstance(x, ast.Break) for x in ast.walk(n)):
            out.append(("infloop", n.lineno))
        if isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef)) \
           and any(isinstance(d, (ast.List, ast.Dict, ast.Set)) for d in n.args.defaults):
            out.append(("mutdefault", n.lineno))
    return out

def db():
    c = sqlite3.connect(DB)
    c.row_factory = sqlite3.Row
    c.executescript("""CREATE TABLE IF NOT EXISTS bug(aid INTEGER, i INTEGER, pat TEXT, line INTEGER, lvl INTEGER, lang TEXT);
    CREATE TABLE IF NOT EXISTS mastery(concept TEXT PRIMARY KEY, bugs INTEGER DEFAULT 0, hints INTEGER DEFAULT 0);""")
    return c

def hint(pat, lvl, line, lang):
    return H[pat][2 if lang == "hi" else 1][lvl - 1].format(l=line)

def bump(c, concept, col):
    c.execute("INSERT OR IGNORE INTO mastery(concept) VALUES (?)", (concept,))
    c.execute(f"UPDATE mastery SET {col}={col}+1 WHERE concept=?", (concept,))

@app.before_request
def limit():
    now, ip = time.time(), request.remote_addr
    HITS[ip] = [t for t in HITS.get(ip, []) if now - t < 60] + [now]
    if len(HITS[ip]) > 60:
        return jsonify(error="Too many requests, slow down"), 429

@app.after_request
def headers(r):
    r.headers["Content-Security-Policy"] = "default-src 'self'"
    r.headers["X-Content-Type-Options"] = "nosniff"
    return r

@app.post("/api/analyse")
def api_analyse():
    d = request.get_json(silent=True) or {}
    code, lang = d.get("code"), "hi" if d.get("lang") == "hi" else "en"
    if not isinstance(code, str) or not code.strip() or len(code) > 5000:
        return jsonify(error="Send 1-5000 characters of Python code"), 400
    found, c = analyse(code), db()
    aid = (c.execute("SELECT COALESCE(MAX(aid),0)+1 FROM bug").fetchone()[0])
    bugs = []
    for i, (pat, line) in enumerate(found):
        c.execute("INSERT INTO bug VALUES (?,?,?,?,1,?)", (aid, i, pat, line, lang))
        bump(c, H[pat][0], "bugs")
        bugs.append({"i": i, "concept": H[pat][0], "line": line, "level": 1, "text": hint(pat, 1, line, lang)})
    c.commit()
    return jsonify(id=aid, bugs=bugs)

@app.post("/api/hint")
def api_hint():
    d = request.get_json(silent=True) or {}
    c = db()
    r = c.execute("SELECT * FROM bug WHERE aid=? AND i=?", (d.get("id"), d.get("i"))).fetchone()
    if not r:
        return jsonify(error="Unknown bug"), 404
    lvl = min(r["lvl"] + 1, 4)  # server decides the next level, client cannot skip
    if lvl > r["lvl"]:
        c.execute("UPDATE bug SET lvl=? WHERE aid=? AND i=?", (lvl, r["aid"], r["i"]))
        bump(c, H[r["pat"]][0], "hints")
    c.commit()
    return jsonify(level=lvl, text=hint(r["pat"], lvl, r["line"], r["lang"]))

@app.get("/api/tracker")
def api_tracker():
    rows = db().execute("SELECT * FROM mastery").fetchall()
    return jsonify([{"concept": r["concept"], "bugs": r["bugs"], "hints": r["hints"],
                     "weak": r["bugs"] > 0 and r["hints"] / r["bugs"] > 2} for r in rows])

@app.get("/")
def home():
    return app.send_static_file("index.html")

if __name__ == "__main__":
    app.run(debug=False)
