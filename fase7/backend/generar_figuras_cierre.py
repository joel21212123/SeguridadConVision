"""Figuras de la evaluación de cierre; no inventa resultados pendientes."""
from generar_figuras_informe import base, guardar, leer, AZUL, VERDE, MORADO, TINTA
import numpy as np

def main():
    a=leer('integral_colab_informe_audio.json')['metricas']['test']
    b=leer('audio_replay_local.json')['metricas']
    fig,ax=base('Audio: efecto de evaluar por ventanas','Mismo test de 105 clips · umbral congelado 0,60')
    x=np.arange(4)
    for j,(v,label,color) in enumerate([([a[k] for k in ['VP','FN','FP','VN']],'Clip completo',AZUL),([b[k] for k in ['TP','FN','FP','TN']],'Ventanas 4 s',MORADO)]):
        pos=x+(-.18 if j==0 else .18)
        ax.bar(pos,v,.32,label=label,color=color)
        for p,n in zip(pos,v): ax.text(p,n+1,str(n),ha='center',color=TINTA)
    ax.set_xticks(x,['VP','FN','FP','VN']);ax.set_ylim(0,99);ax.set_ylabel('Clips');ax.legend(frameon=False)
    fig.subplots_adjust(left=.14,right=.94,bottom=.2,top=.73)
    guardar(fig,'27_audio_replay','Repetición local diagnóstica; scikit-learn 1.8 frente a 1.6.1 del entrenamiento. No es test independiente.')
    r=leer('uclm_continuo_manifest.json')['resumen']
    fig,ax=base('UCLM: grabaciones completas para evaluación','26 videos · 16 positivos, 10 negativos · sin recortar')
    v=[r[k]/1e6 for k in ['bytes_original','bytes_final']]
    ax.bar([0,1],v,.5,color=[AZUL,VERDE])
    for i,n in enumerate(v): ax.text(i,n+5,f'{n:.2f} MB'.replace('.',','),ha='center',color=TINTA,fontweight='bold')
    ax.set_xticks([0,1],['Original','H.264']);ax.set_ylim(0,max(v)*1.2);ax.set_ylabel('Tamaño de videos (MB)')
    fig.subplots_adjust(left=.14,right=.94,bottom=.2,top=.73)
    guardar(fig,'28_uclm_continuo_compresion','Ahorro 21,99 %; SSIM mínimo 0,991084; resolución, FPS, duración y fotogramas conservados.')
if __name__=='__main__': main()
