"""Text + image embeddings against a local llama-server (EmbeddingGemma 2)."""
import base64, json, math, sys, time, urllib.request
URL = "http://127.0.0.1:8090"
def post(path, body):
    r = urllib.request.Request(URL + path, json.dumps(body).encode(), {"Content-Type": "application/json"})
    return json.load(urllib.request.urlopen(r))
def norm(v, dim=None):
    v = v[:dim] if dim else v; n = math.sqrt(sum(x*x for x in v)); return [x/n for x in v]
def cos(a, b): return sum(x*y for x, y in zip(a, b))
def text(t): return norm(post("/v1/embeddings", {"input": t})["data"][0]["embedding"])
MARKER = None
def image(path, caption=""):
    global MARKER
    MARKER = MARKER or json.load(urllib.request.urlopen(URL + "/props"))["media_marker"]
    b64 = base64.b64encode(open(path, "rb").read()).decode()
    out = post("/embeddings", {"content": [{"prompt_string": caption + MARKER, "multimodal_data": [b64]}]})
    e = out[0]["embedding"]; e = e[0] if isinstance(e[0], list) else e
    return norm(e)
if __name__ == "__main__":
    d = sys.argv[1] if len(sys.argv) > 1 else "."
    t0 = time.time()
    q = text("task: search result | query: why is the sky blue")
    good = text("title: none | text: Rayleigh scattering makes short blue wavelengths scatter more in the atmosphere.")
    bad = text("title: none | text: The recipe needs two eggs and a cup of flour.")
    print(f"text: relevant={cos(q,good):.3f} irrelevant={cos(q,bad):.3f}  ({(time.time()-t0)*1000/3:.0f} ms/each, dim={len(q)})")
    t0 = time.time(); red = image(f"{d}/red.png"); blue = image(f"{d}/blue.png"); dt = (time.time()-t0)*500
    for label in ["a solid red square", "a solid blue square"]:
        t = text(f"task: search result | query: {label}")
        print(f"'{label}': red.png={cos(t,red):.3f} blue.png={cos(t,blue):.3f}")
    print(f"image embed: {dt:.0f} ms/each")
    print("MRL 256d red-vs-query:", round(cos(norm(red,256), norm(text('task: search result | query: a solid red square'),256)),3))
