"""Auditoria de presencia por imagen, con referencias visuales revisadas por el asistente."""
import json
from collections import Counter
from pathlib import Path

RAIZ=Path(__file__).resolve().parent/'datos/fase_02'
ALIAS={
    'person':'person','mouse':'mouse','computer mouse':'mouse','comb':'comb','hair comb':'comb',
    'fan':'fan','floor fan':'fan','mechanical fan':'fan','electric fan':'fan','table fan':'fan','desk fan':'fan',
    'headphones':'headphones','headphone':'headphones','headset':'headphones',
    'phone':'phone','cell phone':'phone','iphone':'phone','smartphone':'phone','mobile phone':'phone',
    'remote':'remote','remote control':'remote','neckband':'neckband','wig':'wig','sword':'sword',
}
CLASES=sorted(set(ALIAS.values()))


def evaluar(filas,referencias,umbral=.4):
    conteos={c:Counter(TP=0,FP=0,FN=0,TN=0) for c in CLASES}
    casos=[]
    for fila in filas:
        ref=referencias[fila['id']]
        presentes=set(ref['presentes'])
        detectadas={ALIAS[p['clase'].lower()] for p in fila['predicciones']
                    if p['confianza']>=umbral and p['clase'].lower() in ALIAS}
        errores=[]
        for c in CLASES:
            if c in ref.get('ambiguas',[]):
                continue
            tipo=('TP' if c in detectadas else 'FN') if c in presentes else ('FP' if c in detectadas else 'TN')
            conteos[c][tipo]+=1
            if tipo in ('FP','FN'):
                errores.append(dict(clase=c,tipo=tipo))
        casos.append(dict(id=fila['id'],errores=errores))
    return dict(umbral=umbral,por_clase={c:dict(n) for c,n in conteos.items()},casos=casos)


def main():
    manifest=json.loads((RAIZ/'dataset_objetos/manifest.json').read_text(encoding='utf-8'))
    refs={}
    for r in manifest['imagenes']:
        presentes=['person','fan','headphones']
        if r['id'] in ('9e45889dfb06','2fc70ca5326e'):
            presentes.append('mouse')
        if r['id']=='e30252b5c8e4':
            presentes.append('comb')
        refs[r['id']]=dict(presentes=presentes,ambiguas=['mouse'] if r['id']=='9a5b9b0fb264' else [])
    referencia=dict(revisor='asistente_IA_por_inspeccion_visual',fecha='2026-10-26',
        tipo='presencia_por_imagen_sin_cajas',imagenes=refs,
        limites='Una sola escena, imagenes correlacionadas seleccionadas por errores. No es validacion humana ni ground truth certificada. No usar para entrenar. No evalua localizacion, numero de instancias ni clases ajenas al alcance.')
    (RAIZ/'referencias_presencia_asistente.json').write_text(json.dumps(referencia,indent=2),encoding='utf-8')
    modelos=[]
    originales=json.loads((RAIZ/'comparacion_modelos_fase2.json').read_text(encoding='utf-8'))['modelos']
    for m in originales:
        modelos.append(dict(configuracion=m['modelo']+' /640 predeterminado',**evaluar(m['resultados'],refs)))
    for archivo,detalle in [('experimento_960.json','960'),('experimento_nms.json','640 NMS entre clases desactivado')]:
        for m in json.loads((RAIZ/archivo).read_text()):
            modelos.append(dict(configuracion=m['modelo']+' /'+detalle,**evaluar(m['resultados'],refs)))
    for archivo,detalle in [('perfil_fase2_predicciones.json','texto limitado'),('experimento_visual.json','referencia visual local'),('experimento_26s.json','YOLOE26s PF')]:
        modelos.append(dict(configuracion=detalle,**evaluar(json.loads((RAIZ/archivo).read_text()),refs)))
    salida=dict(tipo='auditoria_diagnostica_de_presencia_no_mAP',referencias=referencia,
        advertencia='Se compararon ajustes sobre estas mismas imagenes; no es una prueba independiente. Los tiempos de los experimentos nuevos coinciden con la prueba de webcam: no sirven para comparar rendimiento aislado.',
        modelos=modelos)
    manifest_cinco=json.loads((RAIZ/'recoleccion/20261023_232519_c1dc0710/manifest.json').read_text(encoding='utf-8'))
    refs_cinco={}
    for r in manifest_cinco['imagenes']:
        presentes=['person','fan']
        if r['id']!='c4e1e7f682b5':
            presentes.append('headphones')
        if r['id'] in ('126ebd54ef8d','3bae006579fc'):
            presentes.append('mouse')
        if r['id']=='17026504d79b':
            presentes.append('comb')
        refs_cinco[r['id']]=dict(presentes=presentes,ambiguas=['fan'] if r['id']=='b7d310b70420' else [])
    salida['comprobacion_otra_sesion']=dict(referencias=refs_cinco,
        nota='Cinco fotos de otra sesion, misma habitacion; no usadas como ejemplos visuales, sin entrenamiento. Revisor: asistente. Sigue siendo una muestra pequena y no independiente del entorno.',
        modelos=[dict(modelo=m['modelo'],**evaluar(m['resultados'],refs_cinco))
                 for m in json.loads((RAIZ/'validacion_cinco.json').read_text())])
    (RAIZ/'revision_asistente_resultados.json').write_text(json.dumps(salida,indent=2),encoding='utf-8')
    for m in modelos:
        print(m['configuracion'],{c:{k:v for k,v in n.items() if k!='TN'} for c,n in m['por_clase'].items() if c in ('person','fan','headphones','mouse','phone','comb')})


if __name__=='__main__':
    main()
