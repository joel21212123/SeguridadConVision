"""Subconjunto acotado de Open Images con cajas oficiales y atribuciones."""
import csv
import hashlib
import io
import json
from collections import Counter,defaultdict
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import cv2
import requests
import yaml

RAIZ=Path(__file__).resolve().parent/'datos/fase_02/openimages'
NOMBRES=['person','cell phone','mouse','headphones','fan','keyboard','remote control']
MAPA={'Person':0,'Man':0,'Woman':0,'Boy':0,'Girl':0,'Mobile phone':1,
      'Computer mouse':2,'Headphones':3,'Mechanical fan':4,'Computer keyboard':5,'Remote control':6}
CUOTAS=[80,70,50,70,50,60,40]
URL_TRAIN='https://storage.googleapis.com/openimages/v6/oidv6-train-annotations-bbox.csv'
URL_META='https://storage.googleapis.com/openimages/2018_04/train/train-images-boxable-with-rotation.csv'


def sesion():
    s=requests.Session();s.trust_env=False
    return s


def cajas_validas(rows,mapa):
    cajas=[]
    for r in rows:
        if r['LabelName'] not in mapa:
            continue
        if r.get('IsGroupOf')=='1' or r.get('IsDepiction')=='1':
            return []
        b=[float(r[k]) for k in ('XMin','YMin','XMax','YMax')]
        if not (0<=b[0]<b[2]<=1 and 0<=b[1]<b[3]<=1):
            raise ValueError('Caja oficial fuera de limites')
        caja=[mapa[r['LabelName']],*b]
        if not any(caja[0]==v[0] and iou_normalizada(caja[1:],v[1:])>.9 for v in cajas):
            cajas.append(caja)
    return cajas


def iou_normalizada(a,b):
    inter=max(0,min(a[2],b[2])-max(a[0],b[0]))*max(0,min(a[3],b[3])-max(a[1],b[1]))
    return inter/max((a[2]-a[0])*(a[3]-a[1])+(b[2]-b[0])*(b[3]-b[1])-inter,1e-12)


def seleccionar_train(mapa):
    salida=RAIZ/'seleccion_train.json'
    if salida.exists():
        return json.loads(salida.read_text())
    seleccion={};cuentas=Counter();grupo=[];actual=None;bytes_leidos=0;marca=0
    def incluir(id,rows):
        if not id:
            return
        cajas=cajas_validas(rows,mapa)
        clases={b[0] for b in cajas}
        if cajas and any(cuentas[c]<CUOTAS[c] for c in clases):
            seleccion[id]=dict(cajas=cajas,origen='train')
            cuentas.update(clases)
    with sesion().get(URL_TRAIN,stream=True,timeout=(10,60)) as respuesta:
        respuesta.raise_for_status()
        def lineas():
            nonlocal bytes_leidos,marca
            for b in respuesta.iter_lines(chunk_size=65536):
                bytes_leidos+=len(b)+1
                if bytes_leidos>220*1024**2:
                    break
                if bytes_leidos-marca>25*1024**2:
                    print('[ANOTACIONES]',round(bytes_leidos/1024**2),'MB; imagenes por clase',dict(cuentas),flush=True)
                    marca=bytes_leidos
                yield b.decode('utf-8')
        for r in csv.DictReader(lineas()):
            id=r['ImageID']
            if actual is not None and id<actual:
                raise ValueError('Anotaciones no ordenadas: no se puede truncar por grupos')
            if id!=actual:
                incluir(actual,grupo)
                if all(cuentas[c]>=CUOTAS[c] for c in range(len(NOMBRES))):
                    break
                actual=id;grupo=[]
            if r['LabelName'] in mapa:
                grupo.append(r)
        # El ultimo grupo se descarta si el flujo se corto por presupuesto.
    if min(cuentas.values(),default=0)<20 or len(cuentas)<len(NOMBRES):
        raise ValueError(f'No se reunieron suficientes ejemplos por clase: {dict(cuentas)}')
    salida.write_text(json.dumps(seleccion,indent=2),encoding='utf-8')
    print('[SELECCION TRAIN]',len(seleccion),dict(cuentas),flush=True)
    return seleccion


def metadatos_train(ids):
    destino=RAIZ/'atribuciones_train.json'
    if destino.exists():
        datos=json.loads(destino.read_text())
        if set(ids)<=set(datos):
            return datos
    datos={};leidos=0;marca=0
    with sesion().get(URL_META,stream=True,timeout=(10,60)) as r:
        r.raise_for_status()
        def lineas():
            nonlocal leidos,marca
            for b in r.iter_lines(chunk_size=65536):
                leidos+=len(b)+1
                if leidos>680*1024**2:
                    raise ValueError('Metadatos superaron el limite previsto')
                if leidos-marca>100*1024**2:
                    print('[ATRIBUCIONES]',round(leidos/1024**2),'MB leidos;',len(datos),'encontradas',flush=True)
                    marca=leidos
                yield b.decode('utf-8')
        for fila in csv.DictReader(lineas()):
            if fila['ImageID'] in ids:
                datos[fila['ImageID']]=fila
                if len(datos)==len(ids):
                    break
    if set(ids)-set(datos):
        raise ValueError('Faltan atribuciones de imagenes de entrenamiento')
    destino.write_text(json.dumps(datos,indent=2),encoding='utf-8')
    return datos


def descargar_imagen(item):
    id,datos=item
    particion=datos['particion'];origen=datos['origen']
    ruta=RAIZ/'images'/particion/f'{id}.jpg'
    if not ruta.exists():
        with sesion().get(f'https://open-images-dataset.s3.amazonaws.com/{origen}/{id}.jpg',timeout=(10,35)) as r:
            r.raise_for_status()
            if len(r.content)>8*1024**2:
                raise ValueError('Imagen demasiado grande')
            ruta.write_bytes(r.content)
    imagen=cv2.imread(str(ruta))
    if imagen is None:
        raise ValueError('Imagen publica ilegible')
    datos['sha256']=hashlib.sha256(ruta.read_bytes()).hexdigest()
    datos['ancho']=imagen.shape[1];datos['alto']=imagen.shape[0]
    lineas=[]
    for c,x1,y1,x2,y2 in datos['cajas']:
        lineas.append(f'{c} {(x1+x2)/2:.7f} {(y1+y2)/2:.7f} {x2-x1:.7f} {y2-y1:.7f}')
    (RAIZ/'labels'/particion/f'{id}.txt').write_text('\n'.join(lineas),encoding='utf-8')
    return id,datos


def main():
    clases=dict(csv.reader((RAIZ/'meta/classes.csv').open(encoding='utf-8')))
    mapa={id:MAPA[nombre] for id,nombre in clases.items() if nombre in MAPA}
    train=seleccionar_train(mapa)
    meta_train=metadatos_train(set(train))
    metas_val={r['ImageID']:r for r in csv.DictReader((RAIZ/'meta/images.csv').open(encoding='utf-8'))}
    grupos=defaultdict(list)
    for r in csv.DictReader((RAIZ/'meta/boxes.csv').open(encoding='utf-8')):
        if r['LabelName'] in mapa:
            grupos[r['ImageID']].append(r)
    validacion={};cuentas=Counter()
    autores_train={m.get('AuthorProfileURL') for m in meta_train.values() if m.get('AuthorProfileURL')}
    for id in sorted(grupos,key=lambda v:hashlib.sha256(('fase2-20261028'+v).encode()).hexdigest()):
        cajas=cajas_validas(grupos[id],mapa);presentes={b[0] for b in cajas}
        if cajas and any(cuentas[c]<25 for c in presentes) and metas_val[id].get('AuthorProfileURL') not in autores_train:
            validacion[id]=dict(cajas=cajas,origen='validation')
            cuentas.update(presentes)
    md5_train={m['OriginalMD5'] for m in meta_train.values() if m.get('OriginalMD5')}
    registros={}
    for particion,seleccion,metas in [('train',train,meta_train),('val',validacion,metas_val)]:
        for id,d in seleccion.items():
            unicas=[]
            for b in d['cajas']:
                if not any(b[0]==v[0] and iou_normalizada(b[1:],v[1:])>.9 for v in unicas):
                    unicas.append(b)
            d['cajas']=unicas
            m=metas[id]
            if not m.get('License','').startswith(('https://creativecommons.org/licenses/by/','http://creativecommons.org/licenses/by/')):
                continue
            if particion=='val' and m.get('OriginalMD5') in md5_train:
                continue
            registros[id]=dict(**d,particion=particion,atribucion=m)
    for tipo in ('images','labels'):
        for particion in ('train','val'):
            (RAIZ/tipo/particion).mkdir(parents=True,exist_ok=True)
    completados={}
    with ThreadPoolExecutor(max_workers=3) as pool:
        for id,d in pool.map(descargar_imagen,registros.items()):
            completados[id]=d
            if len(completados)%25==0:
                print('[IMAGENES]',len(completados),'/',len(registros),flush=True)
    hashes_train={r['sha256'] for r in completados.values() if r['particion']=='train'}
    if any(r['sha256'] in hashes_train for r in completados.values() if r['particion']=='val'):
        raise ValueError('Imagenes duplicadas entre particiones: revisar antes de entrenar')
    for particion in ('train','val'):
        lista=[str((RAIZ/'images'/particion/f'{id}.jpg').resolve())
               for id,r in completados.items() if r['particion']==particion]
        (RAIZ/f'{particion}.txt').write_text('\n'.join(lista)+'\n',encoding='utf-8')
    config=dict(path=str(RAIZ.resolve()),train='train.txt',val='val.txt',names=dict(enumerate(NOMBRES)))
    (RAIZ/'data.yaml').write_text(yaml.safe_dump(config,allow_unicode=True,sort_keys=False),encoding='utf-8')
    manifest=dict(fuente='Open Images; anotaciones oficiales; subconjunto propio',
        anotaciones=URL_TRAIN,metadatos=URL_META,clases=NOMBRES,imagenes=completados,
        limites='Seleccion acotada del inicio de train; no representa el benchmark completo. Evaluacion de Open Images convertida a YOLO: anotacion parcial, grupos/depictions excluidos. No usar las 26 capturas privadas para entrenar.',
        particiones=dict(Counter(d['particion'] for d in completados.values())))
    (RAIZ/'manifest.json').write_text(json.dumps(manifest,ensure_ascii=False,indent=2),encoding='utf-8')
    print('[LISTO]',manifest['particiones'],'Validacion por clase',dict(cuentas),flush=True)


if __name__=='__main__':
    main()
