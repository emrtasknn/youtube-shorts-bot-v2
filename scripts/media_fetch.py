"""Throwaway helper for a reviewer that cannot reach Wikimedia: run on a runner.

Each input line is one of:
  search: <text>        Commons full-text search (any file type), prints titles
  cat: <Category name>  list a Commons category
  info: <File:Title>    print url, size, license, artist
  get: <File:Title> -> <name>   download the original (or 2000px for big images) into media/
"""
import json, os, re, time, urllib.parse, urllib.request
H = {"User-Agent": "BirGaripTarih-studio/1.0 (github actions)"}
API = "https://commons.wikimedia.org/w/api.php?"
def api(**p):
    p["format"] = "json"
    for i in range(4):
        try:
            return json.load(urllib.request.urlopen(urllib.request.Request(API + urllib.parse.urlencode(p), headers=H), timeout=40))
        except Exception as e:
            print("retry", e); time.sleep(5 * (i + 1))
    return {}
def info(title, width=None):
    p = dict(action="query", titles=title, prop="imageinfo", iiprop="url|size|extmetadata|mime")
    if width: p["iiurlwidth"] = width
    for pg in api(**p).get("query", {}).get("pages", {}).values():
        ii = (pg.get("imageinfo") or [{}])[0]
        md = ii.get("extmetadata", {})
        g = lambda k: re.sub("<[^>]+>", "", md.get(k, {}).get("value", ""))[:200]
        return {"title": title, "url": ii.get("url"), "thumb": ii.get("thumburl"), "w": ii.get("width"), "h": ii.get("height"),
                "mime": ii.get("mime"), "size": ii.get("size"), "license": g("LicenseShortName"), "artist": g("Artist"), "desc": g("ImageDescription")[:160]}
    return {}
os.makedirs("media", exist_ok=True)
out = []
for line in os.environ["QUERIES"].splitlines():
    line = line.strip()
    if not line: continue
    kind, _, arg = line.partition(":"); arg = arg.strip()
    time.sleep(1)
    if kind == "search":
        r = api(action="query", list="search", srsearch=arg, srnamespace=6, srlimit=25)
        out.append({"search": arg, "titles": [x["title"] for x in r.get("query", {}).get("search", [])]})
    elif kind == "cat":
        r = api(action="query", list="categorymembers", cmtitle="Category:" + arg, cmlimit=200)
        out.append({"cat": arg, "titles": [x["title"] for x in r.get("query", {}).get("categorymembers", [])]})
    elif kind == "info":
        out.append(info(arg))
    elif kind == "get":
        title, _, name = arg.partition("->")
        i = info(title.strip(), 2000)
        url = i.get("thumb") if i.get("w") and i["w"] > 2000 and i.get("mime", "").startswith("image") else i.get("url")
        for k in range(5):
            try:
                time.sleep(3)
                data = urllib.request.urlopen(urllib.request.Request(url, headers=H), timeout=120).read()
                dest = "media/" + name.strip(); os.makedirs(os.path.dirname(dest), exist_ok=True)
                open(dest, "wb").write(data); i["saved"] = name.strip(); i["bytes"] = len(data); i.pop("error", None); break
            except Exception as e:
                i["error"] = str(e); time.sleep(10 * (k + 1))
        out.append(i)
print("MEDIA_RESULT " + json.dumps(out, ensure_ascii=False))
