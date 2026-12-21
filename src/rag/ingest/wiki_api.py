"""Допоміжні виклики API Simple English Wikipedia (потрібні лише для відбору підмножини)."""
import json
import time
import urllib.error
import urllib.parse
import urllib.request

API = "https://simple.wikipedia.org/w/api.php"
UA = "rag-lab-student/1.0 (educational project)"


def api(delay=0.5, **params):
    """GET-запит до API з очікуванням при обмеженні частоти (HTTP 429)."""
    params.update(format="json", action="query")
    url = API + "?" + urllib.parse.urlencode(params)
    req = urllib.request.Request(url, headers={"User-Agent": UA})
    for _ in range(10):
        try:
            with urllib.request.urlopen(req, timeout=30) as r:
                time.sleep(delay)
                return json.load(r)
        except urllib.error.HTTPError as e:
            if e.code != 429:
                raise
            wait = min(int(e.headers.get("Retry-After", 30)) + 2, 90)
            print(f"  429, чекаю {wait} с...", flush=True)
            time.sleep(wait)
    raise RuntimeError("забагато відповідей 429")


def members(cat, cmtype):
    """Усі члени категорії (cmtype = page | subcat); сторінки лише з основного простору імен."""
    out, cont = [], {}
    extra = {"cmnamespace": 0} if cmtype == "page" else {}
    while True:
        d = api(list="categorymembers", cmtitle=f"Category:{cat}",
                cmtype=cmtype, cmlimit=500, **extra, **cont)
        out += [m["title"] for m in d["query"]["categorymembers"]]
        if "continue" not in d:
            return out
        cont = d["continue"]


def subcats(root):
    return [t.split(":", 1)[1] for t in members(root, "subcat")]
