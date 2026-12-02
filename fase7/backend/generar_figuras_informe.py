"""Genera las figuras vectoriales del informe a partir de evidencias JSON."""
from pathlib import Path
import json

import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.patches import Rectangle
from matplotlib.ticker import MultipleLocator

RAIZ = Path(__file__).resolve().parents[1]
EVIDENCIAS = RAIZ / 'evidencias_fase7'
FIGURAS = RAIZ / 'figuras'
AZUL, VERDE, MORADO, GRIS, ROJO = '#286193', '#167A70', '#7457A6', '#A2AAB4', '#B44D48'
TINTA, SECUNDARIO = '#172B3A', '#526373'
plt.rcParams.update({'font.family':'DejaVu Sans', 'font.size':11, 'axes.labelcolor':SECUNDARIO,
                     'xtick.color':SECUNDARIO, 'ytick.color':TINTA, 'svg.fonttype':'none',
                     'svg.hashsalt':'seguridadconvision-fase7', 'figure.facecolor':'white'})


def leer(nombre):
    return json.loads((EVIDENCIAS/nombre).read_text(encoding='utf-8'))


def base(titulo, subtitulo, figsize=(8.5, 4.0)):
    fig, ax = plt.subplots(figsize=figsize)
    fig.text(.075,.93,titulo,fontsize=17,fontweight='bold',color=TINTA,va='top')
    fig.text(.075,.855,subtitulo,fontsize=10,color=SECUNDARIO,va='top')
    return fig, ax


def barras(ax):
    ax.spines[['top','right','left','bottom']].set_visible(False)
    ax.tick_params(axis='both', length=0)
    ax.set_axisbelow(True)
    ax.grid(axis='x',color='#E6EBEF',linewidth=.8)
    ax.invert_yaxis()


def guardar(fig, nombre, fuente):
    fig.text(.075,.04,fuente,fontsize=8.5,color=SECUNDARIO,va='bottom')
    FIGURAS.mkdir(exist_ok=True)
    fig.savefig(FIGURAS/f'{nombre}.svg',metadata={'Date':None,'Creator':'Seguridad con Visión · Fase 7'})
    plt.close(fig)


def distribucion(d):
    datos=d['particiones'];total=d['videos']
    nombres=['Entrenamiento','Validación','Prueba','Excluidos']
    cantidades=[datos[x] for x in ['train','val','test','excluido_sin_fuente']]
    fig,ax=base('Distribución del dataset',f'{total} clips recopilados · {total-cantidades[-1]} con procedencia identificada')
    fig.subplots_adjust(left=.24,right=.88,bottom=.19,top=.75)
    ax.barh(nombres,cantidades,height=.54,color=[AZUL,VERDE,MORADO,GRIS])
    for i,n in enumerate(cantidades):
        ax.text(n+4,i,f'{n}  ({100*n/total:.1f} %)'.replace('.',','),va='center',color=TINTA,fontweight='bold',fontsize=10)
    ax.set_xlim(0,260);ax.xaxis.set_major_locator(MultipleLocator(50));ax.set_xlabel('Número de clips',labelpad=8)
    barras(ax)
    guardar(fig,'01_particiones_dataset','Fuente: manifiesto de peleas-v1 · asignación por grabación de origen.')


def compresion(d):
    a,b=d['bytes_original']/1e6,d['bytes_final']/1e6
    fig,ax=base('Reducción del almacenamiento','H.264 · resolución y FPS originales · sin recodificar el audio')
    fig.subplots_adjust(left=.23,right=.88,bottom=.22,top=.75)
    ax.barh(['Original','Optimizado'],[a,b],height=.40,color=[GRIS,AZUL])
    for i,x in enumerate((a,b)):
        ax.text(x+1.25,i,f'{x:.2f} MB'.replace('.',','),va='center',color=TINTA,fontweight='bold')
    ax.set_xlim(0,112);ax.xaxis.set_major_locator(MultipleLocator(20));ax.set_xlabel('Tamaño en MB (10⁶ bytes)',labelpad=8)
    barras(ax)
    fig.text(.92,.855,f'−{d["ahorro_porcentaje"]:.2f} %'.replace('.',','),fontsize=13,fontweight='bold',color=VERDE,ha='right',va='top')
    guardar(fig,'02_compresion','Fuente: compresion_resumen.json · 215 conversiones y 85 originales conservados.')


def matriz(d,titulo,nombre,fuente,estado):
    m=d['metricas']['test'];fp=m['FP'];tn=m['TN'];tp=m['TP'];fn=m['FN'];total=fp+tn+tp+fn
    fig,ax=base(titulo,f'Prueba histórica · {total} clips · umbral {d["umbral"]:.3f}'.replace('.',','),figsize=(8.5,5.2))
    fig.subplots_adjust(left=.25,right=.68,bottom=.22,top=.72)
    ax.set_xlim(0,2);ax.set_ylim(2,0);ax.set_aspect('equal')
    vals=[[tn,fp],[fn,tp]];den=[tn+fp,fn+tp];siglas=[['VN','FP'],['FN','VP']]
    for f in range(2):
        for c in range(2):
            bueno=f==c;n=vals[f][c];pct=100*n/max(1,den[f])
            color=VERDE if bueno else ROJO
            ax.add_patch(Rectangle((c,f),1,1,facecolor=color,alpha=.16+.72*(pct/100),edgecolor='white',linewidth=3))
            tinta='white' if pct>=70 else TINTA
            ax.text(c+.5,f+.35,f'{n}',ha='center',va='center',fontsize=22,fontweight='bold',color=tinta)
            ax.text(c+.5,f+.72,f'{siglas[f][c]} · {pct:.1f} %'.replace('.',','),ha='center',va='center',fontsize=10,color=tinta)
    ax.set_xticks([.5,1.5],['Normal','Pelea']);ax.set_yticks([.5,1.5],['Normal','Pelea'])
    ax.set_xlabel('Clase predicha',labelpad=10);ax.set_ylabel('Clase real',labelpad=12)
    ax.tick_params(length=0);ax.spines[:].set_visible(False)
    fpr=100*fp/(fp+tn);recall=100*tp/(tp+fn)
    fig.text(.73,.62,f'{fpr:.1f} %'.replace('.',','),fontsize=21,fontweight='bold',color=ROJO)
    fig.text(.73,.574,'Falsos positivos\nen clips normales',fontsize=10,color=SECUNDARIO,va='top')
    fig.text(.73,.44,f'{recall:.0f} %',fontsize=21,fontweight='bold',color=VERDE)
    fig.text(.73,.395,'Recall de peleas',fontsize=10,color=SECUNDARIO,va='top')
    fig.text(.73,.29,estado,fontsize=10,fontweight='bold',color=ROJO)
    guardar(fig,nombre,fuente)


def comparacion(ref,candidato):
    a=ref['metricas']['test'];b=candidato['metricas']['test']
    def valores(m):
        recall=m['TP']/(m['TP']+m['FN']);esp=m['TN']/(m['TN']+m['FP'])
        return [100*m['precision'],100*recall,100*esp,50*(recall+esp),100*m['f1']]
    fig,ax=base('Comparación de modelos en la prueba histórica','42 clips idénticos · 25 positivos y 17 negativos · evaluación por clip',figsize=(9,5.6))
    fig.subplots_adjust(left=.25,right=.91,bottom=.20,top=.72)
    n=['Precisión','Recall','Especificidad','Exactitud equilibrada','F1'];ys=list(range(len(n)))
    for vals,offset,color,label in [(valores(a),-.18,GRIS,'Referencia: flujo óptico'),(valores(b),.18,AZUL,'Candidato: R3D-18')]:
        ax.barh([i+offset for i in ys],vals,height=.31,color=color,label=label)
        for i,v in enumerate(vals):ax.text(v+1,i+offset,f'{v:.1f} %'.replace('.',','),ha='left',va='center',color=TINTA,fontsize=9)
    ax.set_yticks(ys,n);ax.set_xlim(0,113);ax.set_xticks(range(0,101,20));ax.set_xlabel('Porcentaje',labelpad=8)
    barras(ax);ax.legend(loc='lower left',bbox_to_anchor=(0,1.035),frameon=False,ncol=2,fontsize=9)
    guardar(fig,'05_comparacion_modelos','Fuente: informes de ambos ensayos · test histórico, no prueba externa.')


def curva(historia,candidato):
    x=[v['epoch'] for v in historia];loss=[v['loss'] for v in historia]
    val=[100*v['val']['balanced_accuracy'] for v in historia];e=candidato['epoch_elegida']
    fig,axs=plt.subplots(1,2,figsize=(9,4.5))
    fig.text(.075,.93,'Entrenamiento del clasificador R3D-18',fontsize=17,fontweight='bold',color=TINTA,va='top')
    fig.text(.075,.855,f'{len(historia)} épocas ejecutadas · mejor época {e} · validación de 15 clips',fontsize=10,color=SECUNDARIO,va='top')
    fig.subplots_adjust(left=.10,right=.94,bottom=.22,top=.72,wspace=.28)
    for ax,y,lab,color in zip(axs,[loss,val],['Pérdida de entrenamiento','Exactitud equilibrada de validación (%)'],[AZUL,VERDE]):
        ax.plot(x,y,color=color,linewidth=2);ax.axvline(e,color=MORADO,linestyle='--',linewidth=1.3)
        ax.scatter([e],[y[x.index(e)]],color=MORADO,s=45,zorder=3,edgecolor='white')
        ax.set_title(lab,fontsize=10,fontweight='bold',color=TINTA,pad=12)
        ax.set_xlabel('Época');ax.spines[['top','right']].set_visible(False);ax.grid(color='#E6EBEF',linewidth=.7);ax.set_axisbelow(True)
        ax.tick_params(length=0)
    axs[1].set_ylim(0,105)
    guardar(fig,'06_entrenamiento_r3d','Fuente: historial.json · línea discontinua: época seleccionada con validación; test no ajusta parámetros.')


def airtlab(d):
    a=d['resumen']
    fig,ax=base('Particiones por corpus','499 clips elegibles · conjuntos de prueba separados')
    fig.subplots_adjust(left=.24,right=.90,bottom=.22,top=.70)
    labels=['Entrenamiento','Validación','Prueba']
    viejo=[212,15,42];nuevo=[a['particiones'][k] for k in ('train','val','test')]
    ax.barh(labels,viejo,height=.48,color=AZUL,label='Histórico')
    ax.barh(labels,nuevo,left=viejo,height=.48,color=VERDE,label='AIRTLab')
    for i,(x,y) in enumerate(zip(viejo,nuevo)):
        ax.text(x/2,i,str(x),ha='center',va='center',color='white',fontsize=9)
        ax.text(x+y/2,i,str(y),ha='center',va='center',color='white',fontsize=9)
        ax.text(x+y+6,i,str(x+y),va='center',fontweight='bold',color=TINTA)
    ax.set_xlim(0,385);ax.set_xlabel('Clips');barras(ax)
    ax.legend(loc='lower left',bbox_to_anchor=(0,1.04),frameon=False,ncol=2,fontsize=9)
    guardar(fig,'07_airtlab_particiones','Fuente: manifiestos de los dos corpus · AIRTLab agrupado por escena.')
    fig,ax=base('Compresión del lote AIRTLab','230 clips · H.264 CRF 20 · 1080p → 360p')
    fig.subplots_adjust(left=.23,right=.88,bottom=.22,top=.75)
    vals=[a['bytes_original']/1e6,a['bytes_final']/1e6]
    ax.barh(['Original','Optimizado'],vals,height=.42,color=[GRIS,AZUL])
    for i,v in enumerate(vals):
        ax.text(v+12,i,f'{v:.2f} MB'.replace('.',','),va='center',color=TINTA,fontweight='bold')
    ax.set_xlim(0,875);ax.xaxis.set_major_locator(MultipleLocator(200))
    ax.set_xlabel('Tamaño en MB (10⁶ bytes)');barras(ax)
    fig.text(.92,.855,f'−{a["ahorro_porcentaje"]:.2f} %'.replace('.',','),fontsize=13,fontweight='bold',color=VERDE,ha='right',va='top')
    guardar(fig,'08_airtlab_compresion','Fuente: airtlab_preparacion.json · tamaño de video, sin sobrecarga de paquete.')

def resultados_v2(d,h):
    fig,axs=plt.subplots(1,2,figsize=(10.5,5.5),sharey=True)
    fig.text(.075,.93,'R3D-18: comparación de candidatos',fontsize=17,fontweight='bold',color=TINTA,va='top')
    fig.text(.075,.855,'Prueba por corpus · porcentajes · ambos candidatos experimentales',fontsize=10,color=SECUNDARIO,va='top')
    fig.subplots_adjust(left=.20,right=.95,bottom=.20,top=.68,wspace=.11)
    keys=['precision','recall','balanced_accuracy','f1']
    labels=['Precisión','Recall','Exactitud equilibrada','F1']
    for ax,corpus,titulo in zip(axs,['historico','airtlab'],['Histórico · 42 clips','AIRTLab · 60 clips']):
        for modelo,offset,color,lab in [('v1',-.18,GRIS,'R3D-18 V1'),('v2',.18,AZUL,'R3D-18 V2')]:
            v=[100*d['metricas'][corpus][modelo]['test'][k] for k in keys]
            ax.barh([j+offset for j in range(4)],v,height=.31,color=color,label=lab)
            for j,x in enumerate(v):ax.text(x+1.3,j+offset,f'{x:.1f}'.replace('.',','),va='center',fontsize=8,color=TINTA)
        ax.set_yticks(range(4),labels);ax.set_xlim(0,113);ax.set_xticks(range(0,101,25))
        ax.set_title(titulo,fontsize=11,color=TINTA,fontweight='bold',pad=12);ax.set_xlabel('Porcentaje')
        barras(ax)
    axs[0].set_ylim(3.6,-.6)
    handles,labels=axs[0].get_legend_handles_labels()
    fig.legend(handles,labels,loc='upper center',bbox_to_anchor=(.57,.82),ncol=2,frameon=False,fontsize=9)
    guardar(fig,'09_r3d_v2_metricas','Fuente: informe V2 de Colab · métricas descriptivas de test ya consultados.')
    fig,axs=plt.subplots(1,2,figsize=(10,4.5),sharey=True)
    fig.text(.075,.93,'Menos falsas alarmas, más omisiones',fontsize=17,fontweight='bold',color=TINTA,va='top')
    fig.text(.075,.855,'Errores por corpus en los mismos clips',fontsize=10,color=SECUNDARIO,va='top')
    fig.subplots_adjust(left=.12,right=.93,bottom=.23,top=.68,wspace=.25)
    for ax,corpus,titulo in zip(axs,['historico','airtlab'],['Histórico','AIRTLab']):
        for j,modelo in enumerate(['v1','v2']):
            m=d['metricas'][corpus][modelo]['test']
            for k,off,col,lab in [('FP',-.18,AZUL,'Falsas alarmas'),('FN',.18,ROJO,'Omisiones')]:
                n=m[k];ax.bar(j+off,n,width=.32,color=col,label=lab if j==0 else None)
                ax.text(j+off,n+.45,str(n),ha='center',fontsize=11,fontweight='bold',color=TINTA)
        ax.set_title(titulo,fontsize=12,fontweight='bold',color=TINTA);ax.set_xticks([0,1],['V1','V2']);ax.set_ylim(0,19)
        ax.spines[['top','right','left']].set_visible(False);ax.tick_params(length=0);ax.grid(axis='y',color='#E6EBEF');ax.set_axisbelow(True)
    axs[0].set_ylabel('Clips clasificados incorrectamente')
    a,b=axs[0].get_legend_handles_labels();fig.legend(a,b,loc='upper center',bbox_to_anchor=(.57,.82),ncol=2,frameon=False,fontsize=9)
    guardar(fig,'10_r3d_v2_errores','Fuente: predicciones de test verificadas · ninguna versión aceptada para operación.')
    fig,axs=plt.subplots(1,2,figsize=(10,4.6))
    fig.text(.075,.93,'Entrenamiento R3D-18 V2',fontsize=17,fontweight='bold',color=TINTA,va='top')
    fig.text(.075,.855,f'{len(h)} épocas · mejor época {d["epoch_elegida"]} · 55 clips de validación',fontsize=10,color=SECUNDARIO,va='top')
    fig.subplots_adjust(left=.10,right=.94,bottom=.20,top=.70,wspace=.28)
    x=[r['epoch'] for r in h]
    axs[0].plot(x,[r['loss'] for r in h],color=AZUL,linewidth=2);axs[0].set_title('Pérdida de entrenamiento',fontsize=11,fontweight='bold',color=TINTA)
    axs[1].plot(x,[100*r['val_balanced_macro'] for r in h],color=VERDE,linewidth=2,label='Exactitud equilibrada macro')
    axs[1].plot(x,[100*r['val_fpr_macro'] for r in h],color=ROJO,linewidth=1.5,label='Falsos positivos macro')
    axs[1].set_ylim(0,100);axs[1].set_title('Validación (%)',fontsize=11,fontweight='bold',color=TINTA)
    axs[1].legend(loc='center right',fontsize=8,frameon=False)
    for ax in axs:
        ax.axvline(d['epoch_elegida'],color=MORADO,linestyle='--',linewidth=1.2);ax.set_xlabel('Época');ax.grid(color='#E6EBEF')
        ax.spines[['top','right']].set_visible(False);ax.tick_params(length=0)
    guardar(fig,'11_r3d_v2_historial','Fuente: historial V2 de Colab · selección por validación, no por test.')

def main():
    d=leer('compresion_resumen.json')
    ref=leer('referencia_entrenamiento_no_integrar.json')
    distribucion(d);compresion(d)
    matriz(ref,'Flujo óptico: matriz de confusión','03_matriz_confusion_referencia',
           'Fuente: referencia_entrenamiento_no_integrar.json · porcentajes por clase real.','NO INTEGRAR')
    resultado=EVIDENCIAS/'r3d18_resultado_2026-12-02.json'
    if resultado.exists():
        c=leer(resultado.name)
        matriz(c,'R3D-18: matriz de confusión','04_matriz_confusion_r3d',
               'Fuente: informe.json de Colab · porcentajes por clase real.','EXPERIMENTAL')
        comparacion(ref,c);curva(leer('r3d18_historial_2026-12-02.json'),c)
    if (EVIDENCIAS/'airtlab_preparacion.json').exists():
        airtlab(leer('airtlab_preparacion.json'))
    if (EVIDENCIAS/'r3d18_v2_resultado_2026-12-02.json').exists():
        resultados_v2(leer('r3d18_v2_resultado_2026-12-02.json'),leer('r3d18_v2_historial_2026-12-02.json'))


if __name__=='__main__':
    main()
