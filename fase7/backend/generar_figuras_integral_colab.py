"""Gráficas vectoriales de los resultados realmente ejecutados en Colab."""
from generar_figuras_informe import base,guardar,leer,AZUL,VERDE,MORADO,GRIS,TINTA
import numpy as np
import csv
from pathlib import Path
P=Path(__file__).resolve().parents[1]/'evidencias_fase7'

def main():
    a=leer('integral_colab_informe_audio.json')['metricas']['test']
    c=leer('integral_colab_informe_caidas.json')['metricas']['test']
    w=leer('integral_colab_informe_armas.json')['test']
    fig,ax=base('Sensibilidad y precisión por piloto','Pruebas separadas · 105 clips de audio, 16 de caída, 12 imágenes sintéticas')
    nombres=['Audio','Caídas','Armas']
    x=np.arange(3)
    precision=[a['precision'],c['precision'],w['precision_alarma']]
    recall=[a['recall'],c['recall'],w['recall_alarma']]
    ax.bar(x-.18,np.array(precision)*100,.32,label='Precisión',color=AZUL)
    ax.bar(x+.18,np.array(recall)*100,.32,label='Sensibilidad',color=VERDE)
    for j,values in enumerate([precision,recall]):
        for i,v in enumerate(values):
            ax.text(i+(-.18 if j==0 else .18),v*100+2,f'{v*100:.1f}%'.replace('.',','),ha='center',fontsize=9,color=TINTA)
    ax.set_xticks(x,nombres);ax.set_ylim(0,116);ax.set_ylabel('Porcentaje (%)');ax.legend(loc='lower center',bbox_to_anchor=(.5,1.01),ncol=2,frameon=False)
    fig.subplots_adjust(left=.13,right=.92,bottom=.19,top=.73)
    guardar(fig,'15_integral_colab_metricas','Fuente: informes de Colab; métricas de clasificación por archivo; no comparables como rendimiento de cámaras reales.')
    fig,ax=base('Omisiones y falsas alarmas por módulo','Conteo de errores observados en test, no una tasa por hora')
    vp=[a['VP'],c['TP'],w['VP']];fn=[a['FN'],c['FN'],w['FN']]
    fp=[a['FP'],c['FP'],w['FP']]
    ax.bar(x-.23,vp,.22,label='Positivos detectados',color=VERDE)
    ax.bar(x,fn,.22,label='Positivos omitidos',color='#B65044')
    ax.bar(x+.23,fp,.22,label='Falsas alarmas',color=MORADO)
    for j,values in enumerate([vp,fn,fp]):
        for i,v in enumerate(values):ax.text(i+(j-1)*.23,v+.35,str(v),ha='center',color=TINTA)
    ax.set_xticks(x,nombres);ax.set_ylim(0,23);ax.set_ylabel('Archivos');ax.legend(loc='upper right',frameon=False,fontsize=9)
    fig.subplots_adjust(left=.14,right=.92,bottom=.2,top=.73)
    guardar(fig,'16_integral_colab_errores','Fuente: predicciones individuales comprobadas. Tamaño de test distinto por tarea.')
    rows=list(csv.DictReader((P/'integral_colab_armas_results.csv').open()))
    fig,ax=base('YOLO26: evolución en validación','Piloto sintético · 15 épocas · CPU')
    e=[int(r['epoch']) for r in rows]
    for k,l,col in [('metrics/mAP50(B)','mAP50',AZUL),('metrics/mAP50-95(B)','mAP50-95',VERDE),('metrics/recall(B)','Recall cajas',MORADO)]:
        ax.plot(e,[float(r[k])*100 for r in rows],label=l,color=col,marker='o',markersize=3)
    ax.set_xlabel('Época');ax.set_ylabel('Porcentaje (%)');ax.set_xticks(e);ax.set_ylim(0,65);ax.legend(loc='upper left',frameon=False)
    fig.subplots_adjust(left=.14,right=.92,bottom=.2,top=.73)
    guardar(fig,'17_yolo26_armas_validacion','Fuente: results.csv de Ultralytics; mAP de cajas en validación, no sensibilidad de alarma de test.')
if __name__=='__main__':main()
