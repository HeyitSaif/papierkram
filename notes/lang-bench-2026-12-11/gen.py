# 50,000 random unit vectors of 768 float32 (a ~5,000-file brain with chunks) + one query vector
import numpy as np, sys
n = int(sys.argv[1]) if len(sys.argv) > 1 else 50000
rng = np.random.default_rng(0)
m = rng.standard_normal((n, 768), dtype=np.float32); m /= np.linalg.norm(m, axis=1, keepdims=True)
q = rng.standard_normal(768, dtype=np.float32); q /= np.linalg.norm(q)
m.tofile("vectors.f32"); q.tofile("query.f32"); print(n, "vectors,", m.nbytes / 1e6, "MB")
