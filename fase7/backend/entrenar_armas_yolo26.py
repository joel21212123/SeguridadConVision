"""Prototipo académico YOLO26: arma de fuego visible (no intención ni delito)."""
import argparse, hashlib, json, math, shutil, time
from pathlib import Path
from collections import Counter, defaultdict

def hashfile(path):return hashlib.sha256(Path(path).read_bytes()).hexdigest()

def preparar(fuente,salida):
    """48 train oficiales => 36 train / 12 val; 12 val oficiales => test fijo."""
    groups=defaultdict(list);test=[];seen=set()
    for split in ('train','val'):
        images=sorted((fuente/'images'/split).glob('*.jpg'))
        for image in images:
            label=fuente/'labels'/split/(image.stem+'.txt')
            weapon=[];types=set()
            digest=hashfile(image)
            if digest in seen:raise ValueError('Imagen duplicada')
            seen.add(digest)
            for line in label.read_text().splitlines():
                if not line.strip():continue
                c,*xywh=line.split();c=int(c);v=list(map(float,xywh))
                if c not in range(5) or len(v)!=4 or not all(math.isfinite(x) for x in v):raise ValueError('Etiqueta inválida')
                x,y,w,h=v
                if w<=0 or h<=0 or x-w/2<-.00001 or x+w/2>1.00001 or y-h/2<-.00001 or y+h/2>1.00001:raise ValueError('Caja fuera de imagen')
                if c:types.add(c);weapon.append('0 '+' '.join(xywh))
            if len(types)>1:raise ValueError('Muestra distinta del supuesto de una clase de arma por imagen')
            row={'image':image,'source_split':split,'type':next(iter(types),0),'labels':weapon,'sha256':digest}
            if split=='train':groups[row['type']].append(row)
            else:test.append(row)
    if {k:len(v) for k,v in groups.items()}!={0:12,1:9,2:9,3:9,4:9} or len(test)!=12:raise ValueError('Muestra de origen no coincide')
    rows=[]
    for k,g in sorted(groups.items()):
        g.sort(key=lambda r:hashlib.sha256(('SCV-armas-v1|'+r['image'].name).encode()).hexdigest())
        for i,r in enumerate(g):rows.append((r,'val' if i<(4 if k==0 else 2) else 'train'))
    rows.extend((r,'test') for r in test)
    salida.mkdir(parents=True,exist_ok=False)
    manifest=[]
    for r,split in rows:
        for p in ('images','labels'):(salida/p/split).mkdir(parents=True,exist_ok=True)
        out=salida/'images'/split/r['image'].name
        shutil.copyfile(r['image'],out)
        txt=salida/'labels'/split/(out.stem+'.txt')
        txt.write_text('\n'.join(r['labels'])+('\n' if r['labels'] else ''))
        manifest.append({'archivo':out.relative_to(salida).as_posix(),'etiqueta':txt.relative_to(salida).as_posix(),
            'sha256':r['sha256'],'sha256_label':hashfile(txt),'split':split,'clase_original':r['type'],
            'arma':bool(r['labels']),'cajas':len(r['labels']),'source_split':r['source_split']})
    (salida/'manifest_armas.json').write_text(json.dumps(manifest,indent=2))
    # JSON es también YAML válido; rutas absolutas para Ultralytics.
    config={'path':str(salida.resolve()),'train':'images/train','val':'images/val','test':'images/test','names':{0:'arma_de_fuego_visible'}}
    (salida/'data.yaml').write_text(json.dumps(config,indent=2))
    return manifest

def ejecutar(dataset,salida,epochs=15):
    import torch,ultralytics
    from ultralytics import YOLO
    start=time.perf_counter()
    manifest=json.loads((dataset/'manifest_armas.json').read_text())
    for r in manifest:
        if hashfile(dataset/r['archivo'])!=r['sha256'] or hashfile(dataset/r['etiqueta'])!=r['sha256_label']:raise ValueError('Dataset alterado')
    if salida.exists():raise FileExistsError('Salida debe ser nueva')
    salida.parent.mkdir(parents=True,exist_ok=True)
    device=0 if torch.cuda.is_available() else 'cpu'
    m=YOLO('yolo26n.pt')
    pretrained=hashfile(m.ckpt_path)
    m.train(data=str(dataset/'data.yaml'),epochs=epochs,imgsz=640,batch=4,workers=2,
        device=device,seed=2026,deterministic=True,project=str(salida.parent),name=salida.name,
        exist_ok=False,save=True,save_period=1,plots=True,patience=10)
    best=salida/'weights'/'best.pt'
    if not best.exists():raise FileNotFoundError('No se encontró best.pt')
    m=YOLO(best)
    maps=m.val(data=str(dataset/'data.yaml'),split='test',imgsz=640,batch=4,device=device,
               plots=True,project=str(salida),name='evaluacion_test',exist_ok=False)
    predictions=[]
    for r in manifest:
        if r['split']!='test':continue
        b=m.predict(str(dataset/r['archivo']),imgsz=640,conf=.25,device=device,verbose=False)[0].boxes
        detections=0 if b is None else len(b)
        predictions.append(dict(archivo=r['archivo'],arma=r['arma'],alarma=detections>0,detecciones=detections))
    tp=sum(r['arma'] and r['alarma'] for r in predictions);fn=sum(r['arma'] and not r['alarma'] for r in predictions)
    fp=sum(not r['arma'] and r['alarma'] for r in predictions);tn=sum(not r['arma'] and not r['alarma'] for r in predictions)
    result=dict(estado='piloto_sintetico_no_integrar',modelo='YOLO26n',version=ultralytics.__version__,
        dispositivo=str(device),pesos_base_sha256=pretrained,pesos_best_sha256=hashfile(best),
        manifest_sha256=hashfile(dataset/'manifest_armas.json'),epochs=epochs,segundos=time.perf_counter()-start,
        test=dict(mAP50=float(maps.box.map50),mAP50_95=float(maps.box.map),VP=tp,FP=fp,VN=tn,FN=fn,
                  recall_alarma=tp/max(tp+fn,1),precision_alarma=tp/max(tp+fp,1),conf_alarma=.25),
        limitaciones=['60 imágenes sintéticas CC BY-NC 4.0; no uso comercial sin permiso.',
        '12 test de mismo generador; no evaluación de cámaras reales.','Detectar arma no confirma asalto, muerte, amenaza o intención.',
        'Cajas remapeadas a una clase; imágenes originales conservadas.','No permite estimar falsas alarmas por hora en video.'])
    (salida/'informe_armas.json').write_text(json.dumps(result,indent=2,ensure_ascii=False))
    (salida/'predicciones_armas.json').write_text(json.dumps(predictions,indent=2))
    print(json.dumps(result,indent=2,ensure_ascii=False),flush=True)

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('fuente',type=Path);p.add_argument('dataset',type=Path);p.add_argument('salida',type=Path);p.add_argument('--epochs',type=int,default=15);p.add_argument('--solo-preparar',action='store_true')
    a=p.parse_args()
    if not a.dataset.exists():preparar(a.fuente,a.dataset)
    if not a.solo_preparar:ejecutar(a.dataset,a.salida,a.epochs)
