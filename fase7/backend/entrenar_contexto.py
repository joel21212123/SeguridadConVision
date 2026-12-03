"""Entrenamiento contextual experimental con ventanas anotadas y fuentes separadas."""
import argparse,csv,hashlib,json,math,random
from collections import Counter
from pathlib import Path

CLASES=("transito_normal","entrada_normal","interaccion_fisica","agresion",
        "acceso_forzado_anotado","asalto_anotado","otra_actividad")
SCHEMA="scv-contexto-r3d18-v1"
UMBRAL=.65


def sha(path):
    with path.open("rb") as f:return hashlib.file_digest(f,"sha256").hexdigest()


def leer_manifest(manifest,raiz,comprobar_hash=True):
    raiz=raiz.resolve();rows=[];grupos={};huellas={};rutas={};vistos=set()
    with manifest.open(encoding="utf-8-sig",newline="") as f:
        reader=csv.DictReader(f)
        if not set(("ruta","fuente","particion","clase","inicio_s","fin_s"))<=set(reader.fieldnames or []):
            raise ValueError("Columnas de manifiesto incompletas")
        for idx,r in enumerate(reader,2):
            path=(raiz/r["ruta"]).resolve()
            if not path.is_relative_to(raiz) or not path.is_file():raise ValueError(f"Ruta inválida, fila {idx}")
            part=r["particion"].strip();clase=r["clase"].strip();fuente=r["fuente"].strip()
            ini,fin=float(r["inicio_s"]),float(r["fin_s"])
            if (not fuente or part not in ("train","val","test") or clase not in CLASES or
                not math.isfinite(ini) or not math.isfinite(fin) or ini<0 or not 2<=fin-ini<=8):
                raise ValueError(f"Anotación inválida, fila {idx}")
            if fuente in grupos and grupos[fuente]!=part:raise ValueError("Fuga de fuente entre particiones")
            grupos[fuente]=part
            key=(path,ini,fin)
            if key in vistos:raise ValueError("Ventana duplicada")
            vistos.add(key)
            if path not in rutas:rutas[path]=sha(path) if comprobar_hash else str(path)
            huella=rutas[path]
            if huella in huellas and huellas[huella]!=part:raise ValueError("Video duplicado entre particiones")
            huellas[huella]=part
            rows.append(dict(path=path,huella=huella,fuente=fuente,part=part,clase=clase,inicio=ini,fin=fin))
    counts=Counter((r["part"],r["clase"]) for r in rows)
    for c in CLASES:
        if any(counts[p,c]<n for p,n in (("train",5),("val",2),("test",2))):
            raise ValueError(f"Faltan ejemplos de {c}; mínimo técnico train=5, val/test=2")
    for p in ("train","val","test"):
        if len({r["fuente"] for r in rows if r["part"]==p})<2:raise ValueError(f"Faltan fuentes independientes en {p}")
    return rows


def indices_segmento(fps,n,inicio,fin):
    if not math.isfinite(fps) or not 1<=fps<=120 or n<16 or fin>n/fps+.1:raise ValueError("Metadatos o intervalo inválido")
    lo=math.ceil(inicio*fps);hi=min(n-1,math.ceil(fin*fps)-1)
    idx=[round(lo+i*(hi-lo)/15) for i in range(16)]
    if len(set(idx))!=16:raise ValueError("Menos de 16 cuadros únicos")
    return idx


def extraer(r,model,transform,device,cache):
    import cv2,torch
    key=hashlib.sha256(f"{r['huella']}:{r['inicio']}:{r['fin']}:{SCHEMA}".encode()).hexdigest()
    dest=cache/(key+".pt")
    if dest.is_file():
        v=torch.load(dest,map_location="cpu",weights_only=True)
        if isinstance(v,torch.Tensor) and tuple(v.shape)==(512,) and torch.isfinite(v).all():return v
    cap=cv2.VideoCapture(str(r["path"]))
    try:
        if not cap.isOpened():raise ValueError("Video ilegible")
        idx=indices_segmento(cap.get(cv2.CAP_PROP_FPS),int(cap.get(cv2.CAP_PROP_FRAME_COUNT)),r["inicio"],r["fin"])
        cap.set(cv2.CAP_PROP_POS_FRAMES,idx[0]);frames=[]
        for i in range(idx[0],idx[-1]+1):
            ok,img=cap.read()
            if not ok or img is None:raise ValueError("Decodificación incompleta")
            if i in idx:frames.append(torch.from_numpy(cv2.resize(cv2.cvtColor(img,cv2.COLOR_BGR2RGB),(171,128))).permute(2,0,1))
        if len(frames)!=16:raise ValueError("Cobertura incompleta")
        with torch.inference_mode():v=model(transform(torch.stack(frames)).unsqueeze(0).to(device))[0].cpu()
        if tuple(v.shape)!=(512,) or not torch.isfinite(v).all():raise ValueError("Rasgo inválido")
        torch.save(v,dest)
        return v
    finally:cap.release()


def metricas(y,pred,k):
    mat=[[0]*k for _ in range(k)]
    for a,b in zip(y,pred):
        if 0<=b<k:mat[a][b]+=1
    fs=[]
    for i in range(k):
        tp=mat[i][i];fp=sum(r[i] for r in mat)-tp;fn=sum(1 for a,b in zip(y,pred) if a==i and b!=i)
        fs.append(2*tp/max(1,2*tp+fp+fn))
    return {"n":len(y),"accuracy":sum(a==b for a,b in zip(y,pred))/len(y),"macro_f1":sum(fs)/k,
            "cobertura":sum(b>=0 for b in pred)/len(pred),"matriz_sin_abstenciones":mat,
            "abstenciones":sum(b<0 for b in pred),"f1_por_clase":dict(zip(CLASES,fs))}


def entrenar(rows,salida,epochs,device):
    import torch
    from torch import nn
    from torchvision.models.video import r3d_18,R3D_18_Weights
    torch.manual_seed(2026);random.seed(2026);torch.set_num_threads(2)
    device="cuda" if device=="auto" and torch.cuda.is_available() else "cpu"
    w=R3D_18_Weights.KINETICS400_V1
    model=r3d_18(weights=w).to(device).eval();model.fc=nn.Identity()
    salida.mkdir(parents=True,exist_ok=False);cache=salida/"cache";cache.mkdir()
    X=[];Y=[]
    for i,r in enumerate(rows,1):
        X.append(extraer(r,model,w.transforms(),device,cache));Y.append(CLASES.index(r["clase"]))
        print(f"Rasgos {i}/{len(rows)}",flush=True)
    del model
    X=torch.stack(X);Y=torch.tensor(Y);ix={p:torch.tensor([i for i,r in enumerate(rows) if r["part"]==p]) for p in ("train","val","test")}
    tr=ix["train"];mean=X[tr].mean(0);scale=X[tr].std(0,unbiased=False).clamp_min(1e-5)
    X=(X-mean)/scale
    head=nn.Linear(512,len(CLASES));opt=torch.optim.AdamW(head.parameters(),lr=.001,weight_decay=.01)
    weights=len(tr)/torch.bincount(Y[tr],minlength=len(CLASES)).float()/len(CLASES)
    loss_fn=nn.CrossEntropyLoss(weight=weights)
    best=-1.;state=None;best_epoch=0
    for e in range(epochs):
        head.train()
        for batch in tr[torch.randperm(len(tr))].split(32):
            opt.zero_grad();loss=loss_fn(head(X[batch]),Y[batch]);loss.backward();opt.step()
        head.eval()
        with torch.inference_mode():pred=head(X[ix["val"]]).argmax(1).tolist()
        f1=metricas(Y[ix["val"]].tolist(),pred,len(CLASES))["macro_f1"]
        print(f"Epoca {e+1}: F1 val {f1:.3f}",flush=True)
        if f1>best:
            best=f1;best_epoch=e+1;state={k:v.detach().clone() for k,v in head.state_dict().items()}
    head.load_state_dict(state);head.eval()
    metric={}
    for p in ("train","val","test"):
        with torch.inference_mode():prob=head(X[ix[p]]).softmax(1)
        conf,ids=prob.max(1)
        pred=ids.tolist();abst=[j if s>=UMBRAL else -1 for j,s in zip(pred,conf.tolist())]
        metric[p]={"sin_abstencion":metricas(Y[ix[p]].tolist(),pred,len(CLASES)),
                   "umbral_fijo":metricas(Y[ix[p]].tolist(),abst,len(CLASES))}
    path=salida/"candidato_contexto.pt"
    torch.save({"schema":SCHEMA,"clases":list(CLASES),"head":state,"mean":mean,"scale":scale,"threshold":UMBRAL},path)
    informe={"estado":"experimental_no_validado_operativamente","dispositivo":device,"epoca_val":best_epoch,
             "clases":list(CLASES),"metricas":metric,"sha256":sha(path),"n_ventanas":len(rows),"umbral":UMBRAL}
    (salida/"informe_contexto.json").write_text(json.dumps(informe,indent=2,ensure_ascii=False),encoding="utf8")
    print("SHA256 contexto",informe["sha256"],flush=True)


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--manifest",type=Path,required=True);p.add_argument("--datos",type=Path,required=True)
    p.add_argument("--salida",type=Path);p.add_argument("--solo-validar",action="store_true")
    p.add_argument("--device",choices=["auto","cpu"],default="auto");p.add_argument("--epochs",type=int,default=35)
    a=p.parse_args();rows=leer_manifest(a.manifest,a.datos)
    print("Manifest verificado:",len(rows),"ventanas anotadas, sin fuga de fuente ni de hash.")
    if not a.solo_validar:
        if not a.salida or not 1<=a.epochs<=100:p.error("Salida nueva y épocas 1..100 requeridas")
        entrenar(rows,a.salida,a.epochs,a.device)
    return 0
if __name__=="__main__":raise SystemExit(main())
