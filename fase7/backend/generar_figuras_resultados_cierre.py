"""Figuras finales: datos originales de Colab, no nuevas inferencias."""
from generar_figuras_informe import base, guardar, leer, AZUL, VERDE, MORADO, ROJO, TINTA
import numpy as np
def grouped(title,sub,labels,lists,names,colors,filename,foot,ylim=116,ylabel='Porcentaje (%)',size=(9,4.5)):
    fig,ax=base(title,sub,figsize=size);x=np.arange(len(labels));w=.68/len(lists)
    for j,(v,name,c) in enumerate(zip(lists,names,colors)):
        pos=x+(j-(len(lists)-1)/2)*w
        ax.bar(pos,v,w*.92,label=name,color=c)
        for p,n in zip(pos,v): ax.text(p,n+ylim*.018,f'{n:.1f}'.replace('.',',') if ylabel=='Porcentaje (%)' else str(n),ha='center',fontweight='bold',fontsize=9,color=TINTA)
    ax.set_xticks(x,labels);ax.set_ylim(0,ylim);ax.set_ylabel(ylabel);ax.legend(frameon=False,loc='lower center',bbox_to_anchor=(.5,1.01),ncol=len(lists),fontsize=9)
    ax.spines[['top','right']].set_visible(False);ax.set_axisbelow(True);ax.grid(axis='y',alpha=.18)
    fig.subplots_adjust(left=.12,right=.95,bottom=.2,top=.72);guardar(fig,filename,foot)
def main():
    r=leer('cierre_colab_informe.json')['etapas'];c=r['caidas']['corpus']
    a=c['cauca_test_consultado'];b=c['gmdcsa_transferencia_consultada']
    grouped('Caídas: sensibilidad y especificidad','Comparación por corpus y forma de analizar el mismo clip',
            ['CAUCA\nSensibilidad','CAUCA\nEspecificidad','GMDCSA\nSensibilidad','GMDCSA\nEspecificidad'],
            [[100*d['clip'][m] for d in [a,b] for m in ['recall','especificidad']],[100*d['ventanas_alguna'][m] for d in [a,b] for m in ['recall','especificidad']]],
            ['Clip completo','Ventanas'],[AZUL,MORADO],'29_caidas_cierre_metricas','Fuente: predicciones de 84 clips ya consultados; transferencia GMDCSA no ciega.')
    ac=leer('cierre_colab_verificacion.json')['cauca_alarmas_por_actividad']
    labels=['Atrás','Adelante','Izquierda','Derecha','Sentado','Salto','Rodillas','Recoger','Sentarse','Caminar']
    keys=['Fall backwards','Fall forward','Fall left','Fall right','Fall sitting','Hop','Kneel','Pick up object','Sit down','Walk']
    grouped('Caídas: alarmas por tipo de actividad','CAUCAFall: 2 clips por actividad; 10 caídas y 10 actividades normales',
            labels,[[ac[k]['clip'] for k in keys],[ac[k]['ventanas'] for k in keys]],['Clip completo','Ventanas'],[AZUL,MORADO],'30_caidas_cierre_actividad','Una caída hacia delante recuperada; arrodillarse y recoger objetos provocaron FP.',ylim=2.9,ylabel='Clips con alarma',size=(11,4.6))
    w=r['armas']['resultados'];single=w['alarma'];persist=w['persistente']
    grouped('Armas: el problema de falsas alarmas','26 grabaciones completas: 16 positivas, 10 negativas; 5 muestras/s',
            ['Grabaciones positivas\ncon alarma temporal','Grabaciones negativas\ncon alarma','Intervalos visibles\ndetectados'],
            [[single['grabacion_localizada']['TP'],single['grabacion_localizada']['FP'],single['intervalos']['detectados']],[persist['grabacion_localizada']['TP'],persist['grabacion_localizada']['FP'],persist['intervalos']['detectados']]],
            ['Una muestra','Dos consecutivas'],[AZUL,MORADO],'31_armas_cierre_grabaciones','Totales distintos: 16 positivos, 10 negativos y 24 intervalos; no mide IoU de caja.',ylim=31,ylabel='Cantidad')
    grouped('Armas: desempeño por muestra','941 muestras elegibles: 493 con etiqueta visible y 448 negativas',
            ['Sensibilidad','Especificidad','Precisión','F1'],
            [[100*d['muestras'][k] for k in ['recall','especificidad','precision','f1']] for d in [single,persist]],
            ['Una muestra','Dos consecutivas'],[AZUL,MORADO],'32_armas_cierre_muestras','Fuentes: video completo UCLM, test consultado; umbral fijo 0,05.')
if __name__=='__main__': main()
