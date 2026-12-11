"""Embed two WAVs and texts with EmbeddingGemma 2 on :8090; check audio↔text retrieval."""
import base64,json,sys,time,urllib.request
import numpy as np
B="http://127.0.0.1:8090"
M=json.load(urllib.request.urlopen(B+"/props"))["media_marker"]
def emb(item):
    r=urllib.request.Request(B+"/embeddings",json.dumps({"content":[item]}).encode(),{"Content-Type":"application/json"})
    t=time.time(); o=json.load(urllib.request.urlopen(r,timeout=120)); dt=time.time()-t
    v=np.array(o[0]["embedding"]); v=v.reshape(-1,v.shape[-1]).mean(0) if v.ndim>1 else v
    return v/np.linalg.norm(v), dt
au={}
for f in sys.argv[1:]:
    b=base64.b64encode(open(f,"rb").read()).decode()
    au[f],dt=emb({"prompt_string":"title: none | text: "+M,"multimodal_data":[b]}); print(f"audio {f}: dim {len(au[f])}, {dt*1000:.0f} ms")
qs=["task: search result | query: tax return deadline","task: search result | query: food menu pizza"]
tv=[emb(q)[0] for q in qs]
for q,v in zip(qs,tv):
    print(q.split("query: ")[1], {f.split('/')[-1]:round(float(v@a),3) for f,a in au.items()})
