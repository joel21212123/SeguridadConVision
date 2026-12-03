"""Prueba end-to-end con HTTP real y una imagen sintética. No imprime credenciales."""
import argparse,io,json,hashlib
from pathlib import Path
from uuid import uuid4
from datetime import datetime,timezone
import httpx
from PIL import Image

def main():
    p=argparse.ArgumentParser()
    p.add_argument("--data-dir",type=Path,default=Path(".datos"))
    a=p.parse_args()
    d=json.loads((a.data_dir/"tokens.json").read_text())
    results=[]
    with httpx.Client(base_url="http://127.0.0.1:8086",timeout=15,trust_env=False) as c:
        def call(method,path,role,expect,**kwargs):
            h={"Authorization":"Bearer "+d["users"][role]["token"],**kwargs.pop("headers",{})} if role else kwargs.pop("headers",{})
            r=c.request(method,path,headers=h,**kwargs)
            assert r.status_code==expect,(method,path,r.status_code,expect)
            results.append({"method":method,"path":path,"status":r.status_code})
            return r
        call("GET","/health",None,200)
        call("GET","/api/v1/me",None,401)
        call("GET","/api/v1/me","admin",200)
        device="demo_"+uuid4().hex[:10]
        cam=call("POST","/api/v1/cameras","admin",201,json={"site_id":d["site_id"],"name":"Cámara sintética","device_code":device}).json()
        call("POST","/api/v1/cameras","viewer",403,json={"site_id":d["site_id"],"name":"No permitida","device_code":device+"_x"})
        body={"camera_id":cam["id"],"source_event_id":"demo_"+uuid4().hex,"event_type":"caida_visible","observed_at":datetime.now(timezone.utc).isoformat(),"score":.8,"model_name":"simulado"}
        r=call("POST","/api/v1/events","operator",201,json=body)
        event=r.json()["id"]
        call("POST","/api/v1/events","operator",200,json=body)
        call("POST","/api/v1/events","viewer",403,json=body)
        call("GET",f"/api/v1/events/{event}","other",404)
        f=io.BytesIO();Image.new("RGB",(32,32),(80,120,200)).save(f,"PNG");b=f.getvalue();h=hashlib.sha256(b).hexdigest()
        call("POST",f"/api/v1/events/{event}/evidences","operator",201,content=b,headers={"Content-Type":"image/png"})
        assert call("GET",f"/api/v1/events/{event}/evidences/{h}","viewer",200).content==b
        call("GET",f"/api/v1/events/{event}/evidences/{h}","other",404)
        review={"status":"revisado","note":"Revisión del ejemplo sintético","expected_version":1}
        call("PATCH",f"/api/v1/events/{event}/review","operator",200,json=review)
        call("PATCH",f"/api/v1/events/{event}/review","operator",409,json=review)
        call("GET","/api/v1/audit","admin",200,params={"site_id":d["site_id"]})
        call("GET","/api/v1/audit","viewer",403,params={"site_id":d["site_id"]})
    # Mask logical identifiers of demo data in the test report.
    import re
    for r in results: r["path"]=re.sub(r"/[0-9a-f-]{36}(?=/|$)","/{uuid}",r["path"]);r["path"]=re.sub(r"/[0-9a-f]{64}$","/{sha256}",r["path"])
    print(json.dumps({"estado":"ok","modo":"test","http_checks":len(results),"resultados":results},ensure_ascii=False,indent=2))
if __name__=="__main__":main()
