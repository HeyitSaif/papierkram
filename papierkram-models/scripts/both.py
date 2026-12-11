"""Chat on :8080 while :8081 runs two 20-field extractions at once."""
import importlib.util,sys,time,concurrent.futures as cf
sys.argv=["x","8081","--only","none"]
spec=importlib.util.spec_from_file_location("t",__file__.replace("both.py","test_llm.py")); t=importlib.util.module_from_spec(spec); spec.loader.exec_module(t)
chat=lambda: (setattr(t,"URL","http://127.0.0.1:8080/v1/chat/completions"), t.post({"messages":[{"role":"user","content":t.SPEED_PROMPT}],"max_tokens":300,"temperature":0,**t.NOTHINK}))[1]
def ext():
    import json,urllib.request
    b={"messages":t.EXTRACT_MSG,"max_tokens":1200,"temperature":0,"response_format":{"type":"json_schema","json_schema":{"name":"v","schema":t.SCHEMA,"strict":True}},**t.NOTHINK}
    s=time.time(); r=json.load(urllib.request.urlopen(urllib.request.Request("http://127.0.0.1:8081/v1/chat/completions",json.dumps(b).encode(),{"Content-Type":"application/json"}),timeout=600)); r["_wall"]=round(time.time()-s,2); return r
with cf.ThreadPoolExecutor(3) as ex:
    e1,e2=ex.submit(ext),ex.submit(ext); time.sleep(0.3); c=ex.submit(chat)
    print({"chat_alongside":t.tim(c.result()),"extract1":t.tim(e1.result()),"extract2":t.tim(e2.result())})
