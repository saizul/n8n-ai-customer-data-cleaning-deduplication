#!/usr/bin/env python3
"""CI: every workflow file is valid n8n JSON, connections point at real nodes, no secrets or real credential ids."""
import json, glob, re, sys
bad = 0
for f in sorted(glob.glob("workflows/*.json")):
    d = json.load(open(f))
    names = {n["name"] for n in d["nodes"]}
    for src, kinds in d["connections"].items():
        assert src in names, (f, src)
        for outs in kinds.values():
            for out in outs:
                for c in out:
                    assert c["node"] in names, (f, c["node"])
    txt = open(f).read()
    if re.search(r"gsk_[A-Za-z0-9]{10}|sk-or-v1-|sk-proj-|AIza[0-9A-Za-z_-]{20}|ghp_[A-Za-z0-9]{20}", txt):
        print("secret-like string in", f); bad = 1
    for n in d["nodes"]:
        for k, v in (n.get("credentials") or {}).items():
            if not v["id"].endswith("_CREDENTIAL_ID"):
                print("real credential id in", f, n["name"]); bad = 1
    print("ok", f, len(d["nodes"]), "nodes")
html = open("ui/index.html").read()
assert html.startswith("<!DOCTYPE html>") and "</html>" in html
sys.exit(bad)
