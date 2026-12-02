"""Resultados reales del candidato CAUCAFall V2."""
from generar_figuras_informe import base,guardar,leer,AZUL,VERDE,MORADO,TINTA
import numpy as np

def main():
 r=leer('cauca_colab_informe.json');m=r['metricas']['test']
 fig,ax=base('CAUCAFall: matriz de confusión','Test de 20 clips · dos participantes no vistos durante el entrenamiento',figsize=(7.6,4.8))
 a=np.array([[m['TN'],m['FP']],[m['FN'],m['TP']]])
 ax.imshow(a,cmap='Blues',vmin=0,vmax=10);ax.set_xticks([0,1],['Sin alarma','Alarma']);ax.set_yticks([0,1],['Actividad normal','Caída'])
 ax.set_xlabel('Predicción');ax.set_ylabel('Etiqueta real')
 for (i,j),n in np.ndenumerate(a):ax.text(j,i,str(n),ha='center',va='center',fontsize=24,fontweight='bold',color='white' if n>5 else TINTA)
 fig.subplots_adjust(left=.28,right=.88,bottom=.19,top=.75)
 guardar(fig,'24_cauca_colab_matriz','Fuente: predicciones individuales verificadas; clips simulados, no evaluación de video continuo.')
 fig,ax=base('CAUCAFall: sensibilidad por tipo de caída','Dos clips de prueba por actividad · omisiones concentradas en caídas hacia delante')
 names=['Atrás','Adelante','Izquierda','Derecha','Desde sentado'];keys=['Fall backwards','Fall forward','Fall left','Fall right','Fall sitting']
 v=[r['test_por_actividad'][k]['alarmas'] for k in keys];x=np.arange(len(v))
 ax.bar(x,v,color=[VERDE if n else '#B65044' for n in v],width=.6)
 for j,n in enumerate(v):ax.text(j,n+.07,f'{n}/2',ha='center',fontweight='bold',color=TINTA)
 ax.set_xticks(x,names);ax.set_ylim(0,2.5);ax.set_yticks([0,1,2]);ax.set_ylabel('Caídas detectadas')
 fig.subplots_adjust(left=.14,right=.94,bottom=.2,top=.73)
 guardar(fig,'25_cauca_colab_actividad','Fuente: resultados test por actividad; no extrapolar a población general.')
 fig,ax=base('CAUCAFall: cobertura de señales','100/100 clips con cobertura mínima de caja · promedio por partición')
 x=np.arange(3);s=['train','val','test'];names=['Train','Val','Test']
 for j,(k,l,c) in enumerate([('cobertura_caja','Caja',AZUL),('cobertura_pose','Pose',MORADO)]):
  v=[100*r['cobertura'][q][k] for q in s];pos=x+(-.18 if j==0 else .18)
  ax.bar(pos,v,.32,color=c,label=l)
  for p,n in zip(pos,v):ax.text(p,n+1.8,f'{n:.1f}%'.replace('.',','),ha='center',fontsize=9,color=TINTA)
 ax.set_xticks(x,names);ax.set_ylim(0,116);ax.set_ylabel('Cobertura promedio (%)');ax.legend(loc='lower center',bbox_to_anchor=(.5,1.01),ncol=2,frameon=False)
 fig.subplots_adjust(left=.14,right=.94,bottom=.2,top=.73)
 guardar(fig,'26_cauca_colab_cobertura','Fuente: informe Colab; proporción de muestras con caja / pose válida, no exactitud de la alarma.')
if __name__=='__main__':main()
