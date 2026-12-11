"""Time a model2vec static model on 1,000 short texts and check a German/English retrieval sanity case."""
import sys,time
import numpy as np
from model2vec import StaticModel
t=time.time(); m=StaticModel.from_pretrained(sys.argv[1]); load=time.time()-t
base=["Erinnerung Einkommensteuererklärung Frist 15. Januar","Pizza Margherita 9,50 Euro Speisekarte","Stromrechnung Vattenfall Dezember",
      "Meeting notes: launch moved to March","Arzttermin Dr. Weber Dienstag","Flight to Lisbon booking confirmation","Mietvertrag Kündigungsfrist drei Monate","Gym membership invoice"]
texts=[f"{base[i%8]} #{i}" for i in range(1000)]
m.encode(texts[:10])
t=time.time(); E=m.encode(texts); dt=time.time()-t
q=m.encode(["tax deadline","food menu","rent contract notice"]); D=m.encode(base)
norm=lambda x:x/np.linalg.norm(x,axis=1,keepdims=True); S=norm(q)@norm(D).T
print(f"{sys.argv[1].split('/')[-1]}: load {load*1000:.0f} ms, 1000 texts {dt*1000:.0f} ms ({1000/dt:,.0f}/s), dim {E.shape[1]}")
for qq,row in zip(["tax deadline","food menu","rent contract notice"],S): print(f"  {qq!r} -> {base[int(row.argmax())]!r}")
