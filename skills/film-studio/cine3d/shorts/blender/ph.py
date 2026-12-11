"""Poly Haven (CC0) fetch with a local cache: textures (diff/nor_gl/rough jpg), HDRIs (hdr), models (gltf + files)."""
import json, os, urllib.request
CACHE = os.environ.get("PH_CACHE", os.path.expanduser("~/.cache/polyhaven"))
UA = {"User-Agent": "shorts3d-pipeline/1.0"}
def _get(url, path):
    if not os.path.exists(path):
        os.makedirs(os.path.dirname(path), exist_ok=True)
        req = urllib.request.Request(url, headers=UA)
        with urllib.request.urlopen(req, timeout=300) as r, open(path + ".part", "wb") as f: f.write(r.read())
        os.replace(path + ".part", path)
    return path
def files(asset):
    p = os.path.join(CACHE, "api", asset + ".json")
    _get(f"https://api.polyhaven.com/files/{asset}", p)
    return json.load(open(p))
def texture(asset, res="1k"):
    d = files(asset); out = {}
    for k, key in (("diff", "Diffuse"), ("nor", "nor_gl"), ("rough", "Rough")):
        if key in d:
            u = d[key][res]["jpg"]["url"]; out[k] = _get(u, os.path.join(CACHE, "tex", asset, os.path.basename(u)))
    return out
def hdri(asset, res="2k"):
    u = files(asset)["hdri"][res]["hdr"]["url"]
    return _get(u, os.path.join(CACHE, "hdri", os.path.basename(u)))
def model(asset, res="1k"):
    g = files(asset)["gltf"][res]["gltf"]; base = os.path.join(CACHE, "models", asset, res)
    main = _get(g["url"], os.path.join(base, os.path.basename(g["url"])))
    for rel, inc in g.get("include", {}).items(): _get(inc["url"], os.path.join(base, rel))
    return main
