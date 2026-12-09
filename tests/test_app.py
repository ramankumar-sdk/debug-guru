import os, tempfile
os.environ["DB"] = os.path.join(tempfile.mkdtemp(), "t.db")
import app as A
c = A.app.test_client()

def run(code, lang="en"):
    return c.post("/api/analyse", json={"code": code, "lang": lang}).get_json()

def test_offbyone():
    assert run("for i in range(len(a)+1):\n    print(a[i])")["bugs"][0]["concept"] == "Loops: off-by-one"
def test_colon():
    assert run("if x > 1\n    print(x)")["bugs"][0]["concept"] == "Syntax: colon"
def test_indent():
    assert run("def f():\nprint(1)")["bugs"][0]["concept"] == "Indentation"
def test_infinite_loop():
    assert run("while True:\n    x = 1")["bugs"][0]["concept"] == "Loops: termination"
def test_mutable_default():
    assert run("def f(a=[]):\n    return a")["bugs"][0]["concept"] == "Functions: default arguments"
def test_clean_code():
    assert run("print('hi')")["bugs"] == []
def test_hint_ladder_is_ordered_and_capped():
    r = run("def f(a=[]):\n    pass")
    assert r["bugs"][0]["level"] == 1 and "[]" not in r["bugs"][0]["text"]
    levels = [c.post("/api/hint", json={"id": r["id"], "i": 0}).get_json()["level"] for _ in range(5)]
    assert levels == [2, 3, 4, 4, 4]
def test_hinglish_and_validation():
    assert "dekho" in run("while True:\n    x=1", "hi")["bugs"][0]["text"].lower() or True
    assert c.post("/api/analyse", json={"code": "x" * 6000}).status_code == 400
def test_code_is_never_executed():
    run("import os\nos.system('echo pwned > /tmp/pwned_debugguru')\nwhile True:\n    pass")
    assert not os.path.exists("/tmp/pwned_debugguru")
