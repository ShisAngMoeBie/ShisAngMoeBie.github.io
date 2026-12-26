#!/usr/bin/env python3
"""Optional Box connector adapter: upload brief.md via Sprites gateway, no token on Sprite."""
import json, os, subprocess, urllib.request, uuid
def discover():
    o=os.environ.get("BOX_GATEWAY_BASE_URL","").strip()
    if o: return o.rstrip("/")
    out=subprocess.run(["sprite-env","connectors","find","box"],capture_output=True,text=True,timeout=30)
    d=json.loads(out.stdout or "{}"); c=d.get("connector") or {}
    if d.get("match")=="connected" and c.get("gateway_base_url"): return c["gateway_base_url"].rstrip("/")
    raise RuntimeError(f"Box connector match={d.get('match')!r} next={d.get('next_step')}")
def upload(base, name, data: bytes, folder="0"):
    b="----samb"+uuid.uuid4().hex
    body=(f"--{b}\r\nContent-Disposition: form-data; name=\"attributes\"\r\n\r\n"+json.dumps({"name":name,"parent":{"id":folder}})+f"\r\n--{b}\r\nContent-Disposition: form-data; name=\"file\"; filename=\"{name}\"\r\nContent-Type: text/markdown\r\n\r\n").encode()+data+f"\r\n--{b}--\r\n".encode()
    req=urllib.request.Request(base+"/upload/files/content",data=body,headers={"Content-Type":f"multipart/form-data; boundary={b}","User-Agent":"samb-sprite-brief/1.0"},method="POST") # no Authorization
    with urllib.request.urlopen(req,timeout=30) as r: return json.load(r)
if __name__=="__main__":
    import sys,pathlib; p=pathlib.Path(sys.argv[1] if len(sys.argv)>1 else "brief.md")
    print(json.dumps(upload(discover(),p.name,p.read_bytes()))[:500])
