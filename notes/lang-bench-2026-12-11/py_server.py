# Python: FastAPI + uvicorn (what papierkram-api uses) + numpy (Accelerate BLAS) + sqlite3
import sqlite3, sys, numpy as np, uvicorn
from fastapi import FastAPI
DIM = 768
M = np.fromfile("vectors.f32", dtype=np.float32).reshape(-1, DIM) if "--novec" not in sys.argv else np.zeros((0, DIM), np.float32)
Q = np.fromfile("query.f32", dtype=np.float32)
db = sqlite3.connect("file:brain.sqlite?mode=ro", uri=True, check_same_thread=False)
app = FastAPI()
@app.get("/health")
def health(): return {"ok": True}
@app.get("/search")
def search(q: str = "menu"):
    fts = db.execute("SELECT id, bm25(files_fts) FROM files_fts WHERE files_fts MATCH ? ORDER BY 2 LIMIT 20", (q,)).fetchall()
    dense = []
    if len(M):
        s = M @ Q
        top = np.argpartition(-s, 10)[:10]
        top = top[np.argsort(-s[top])]
        dense = [[int(i), float(s[i])] for i in top]
    return {"fts": [[r[0], r[1]] for r in fts], "dense": dense}
if __name__ == "__main__":
    uvicorn.run(app, host="127.0.0.1", port=int(sys.argv[1]), log_level="warning", access_log=False)
