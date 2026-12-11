import json,sys,time,urllib.request
port=sys.argv[1]; doc=open(sys.argv[2]).read()
def go(text):
    b={"messages":[{"role":"user","content":text+"\n\nSummarise the key deadlines in 150 words."}],"max_tokens":200,"temperature":0,"chat_template_kwargs":{"enable_thinking":False},"cache_prompt":False}
    r=json.load(urllib.request.urlopen(urllib.request.Request(f"http://127.0.0.1:{port}/v1/chat/completions",json.dumps(b).encode(),{"Content-Type":"application/json"}),timeout=600))
    return r["timings"]
go("hi")
t=go(doc); print(json.dumps({"prompt_tokens":t["prompt_n"],"prompt_tps":round(t["prompt_per_second"]),"gen_tps_at_depth":round(t["predicted_per_second"],1)}))
