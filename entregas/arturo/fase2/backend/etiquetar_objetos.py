"""Editor local de cajas: no ejecuta IA ni usa webcam."""
import argparse
import json
from pathlib import Path
import cv2

from dataset_objetos import (CLASES, TRADUCCION, DESTINO, MANIFIESTO, preparar, guardar, exportar_revisadas)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--segundos', type=float, default=0, help='Duracion de comprobacion; 0 ilimitado')
    parser.add_argument('--manifest', type=Path)
    parser.add_argument('--ultima-recoleccion', action='store_true')
    args = parser.parse_args()
    if args.ultima_recoleccion:
        if args.manifest:
            parser.error('Elige manifest o ultima-recoleccion')
        raiz = Path(__file__).resolve().parent / 'datos/fase_02/recoleccion'
        candidatas = sorted(raiz.glob('*/manifest.json'),key=lambda p:p.stat().st_mtime,reverse=True)
        args.manifest = next((p for p in candidatas if json.loads(p.read_text(encoding='utf-8')).get('imagenes')),None)
        if args.manifest is None:
            parser.error('Todavia no hay una recoleccion con fotos')
    ruta_manifest = args.manifest.resolve() if args.manifest else MANIFIESTO
    datos = json.loads(ruta_manifest.read_text(encoding='utf-8')) if args.manifest else preparar()
    destino = ruta_manifest.parent
    clases = datos.get('clases', CLASES)
    nombres = datos.get('traduccion', TRADUCCION if clases == CLASES else clases)
    if not datos.get('imagenes'):
        parser.error('Esta sesion todavia no tiene fotos. Recolecta ejemplos primero.')
    def persistir():
        guardar(datos, ruta_manifest)
    registros = datos['imagenes']
    seleccion = next((i for i, r in enumerate(registros) if r['anotaciones'] and r['estado'] != 'revisada_por_usuario'), 0)
    clase = 0
    arrastre = None
    titulo = f'Revisar objetos | 1-{len(clases)} clase | Enter confirma | N/P cambia | Q salir'
    iniciado = cv2.getTickCount() / cv2.getTickFrequency()

    def modificado():
        registros[seleccion]['estado'] = 'pendiente_revision_usuario'
        persistir()

    def mouse(evento, x, y, flags, param):
        nonlocal arrastre
        r = registros[seleccion]
        if y < 100:
            if evento == cv2.EVENT_LBUTTONUP:
                arrastre = None
            return
        x, y = max(0, min(x, r['ancho'])), max(0, min(y - 100, r['alto']))
        if evento == cv2.EVENT_LBUTTONDOWN:
            arrastre = (x, y)
        elif evento == cv2.EVENT_LBUTTONUP and arrastre:
            x1, x2 = sorted([arrastre[0], x]); y1, y2 = sorted([arrastre[1], y])
            arrastre = None
            if x2-x1 >= 4 and y2-y1 >= 4:
                r['anotaciones'].append(dict(clase=clase, xyxy=[x1,y1,x2,y2], origen='usuario'))
                modificado()
        elif evento == cv2.EVENT_RBUTTONDOWN:
            candidatos = [(i, (a['xyxy'][2]-a['xyxy'][0])*(a['xyxy'][3]-a['xyxy'][1]))
                          for i,a in enumerate(r['anotaciones'])
                          if a['xyxy'][0] <= x <= a['xyxy'][2] and a['xyxy'][1] <= y <= a['xyxy'][3]]
            if candidatos:
                r['anotaciones'].pop(min(candidatos, key=lambda t:t[1])[0]); modificado()

    cv2.namedWindow(titulo, cv2.WINDOW_AUTOSIZE)
    cv2.setMouseCallback(titulo, mouse)
    print('[EDITOR] No usa webcam. Clases:', ', '.join(f'{i+1} {c}' for i,c in enumerate(nombres)), flush=True)
    print('[EDITOR] Arrastra para crear caja. Click derecho elimina. U deshace ultima caja.', flush=True)
    print('[EDITOR] Enter confirma imagen; N/P navega; E exporta solo revisadas; Q sale.', flush=True)
    try:
        primera = True
        while True:
            r = registros[seleccion]
            imagen = cv2.imread(str(destino / r['imagen']))
            if imagen is None:
                raise ValueError('No se pudo cargar la imagen')
            for a in r['anotaciones']:
                x1,y1,x2,y2 = map(int,a['xyxy'])
                cv2.rectangle(imagen,(x1,y1),(x2,y2),(0,220,0),2)
                cv2.putText(imagen,nombres[a['clase']],(x1,max(18,y1-4)),cv2.FONT_HERSHEY_SIMPLEX,.5,(0,220,0),1)
            vista = cv2.copyMakeBorder(imagen,100,0,0,0,cv2.BORDER_CONSTANT,value=(25,25,25))
            textos = [f"{seleccion+1}/{len(registros)} | {r['id']} | {r['estado']}",
                      f'Clase: {nombres[clase]} | '+ ' '.join(f'{i+1}:{n}' for i,n in enumerate(nombres)),
                      'Arrastrar: caja | Derecho: borrar | U: quitar ultima | Enter: confirmar',
                      'N/P: siguiente/anterior | E: exportar revisadas | Q: salir']
            for i,t in enumerate(textos):
                cv2.putText(vista,t,(6,20+i*23),cv2.FONT_HERSHEY_SIMPLEX,.43,(255,255,255),1)
            cv2.imshow(titulo,vista)
            if primera:
                print('[OK] Editor abierto; borradores pendientes de tu revision.',flush=True); primera=False
            tecla = cv2.waitKey(30)&0xff
            if tecla in (27,ord('q')) or cv2.getWindowProperty(titulo,cv2.WND_PROP_VISIBLE)<1:
                break
            if ord('1') <= tecla < ord('1') + len(clases):
                clase = tecla-ord('1')
            elif tecla in (ord('n'),ord('p')):
                seleccion = (seleccion + (1 if tecla==ord('n') else -1))%len(registros); arrastre=None
            elif tecla in (10,13):
                for a in r['anotaciones']:
                    a['origen'] = 'revisada_por_usuario'
                r['estado']='revisada_por_usuario'; persistir()
                seleccion=(seleccion+1)%len(registros);arrastre=None
            elif tecla==ord('u') and r['anotaciones']:
                r['anotaciones'].pop();modificado()
            elif tecla==ord('e'):
                carpeta,total=exportar_revisadas(datos,destino)
                print('[EXPORTACION]',total,'imagenes revisadas:',carpeta,flush=True)
            if args.segundos and cv2.getTickCount()/cv2.getTickFrequency()-iniciado>=args.segundos:
                break
    finally:
        persistir();cv2.destroyAllWindows()


if __name__ == '__main__':
    main()
