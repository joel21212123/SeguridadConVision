"""Figuras SVG para el paso de seguridad integral."""
from generar_figuras_informe import base,barras,guardar,leer,AZUL,VERDE,MORADO,GRIS,TINTA
def main():
    d=leer('seguridad_integral_preparacion.json')
    s=d['caidas']
    fig,ax=base('Compresión de videos de caídas',f"64 clips · {s['modos']['h264_redimensionado']} optimizados · {s['modos']['original']} originales preservados")
    fig.subplots_adjust(left=.23,right=.86,bottom=.22,top=.72)
    v=[s['bytes_original']/1e6,s['bytes_final']/1e6]
    ax.barh(['Original','Optimizado'],v,color=[GRIS,AZUL],height=.48)
    for i,n in enumerate(v):ax.text(n+5,i,f'{n:.2f} MB'.replace('.',','),va='center',fontweight='bold',color=TINTA)
    ax.set_xlim(0,max(v)*1.25);ax.set_xlabel('Tamaño de los clips (MB)');barras(ax)
    guardar(fig,'12_gmdcsa_compresion','Fuente: manifiesto de GMDCSA24; verificación temporal, decodificación y SSIM.')
    fig,ax=base('Particiones de los nuevos pilotos','Datos para caídas y armas visibles · cantidades verificadas')
    fig.subplots_adjust(left=.24,right=.9,bottom=.27,top=.69)
    splits=['train','val','test'];names=['Entrenamiento','Validación','Prueba']
    for i,k in enumerate(splits):
        a=s['particiones'][k];b=d['armas']['por_particion'][k]
        ax.barh(i-.15,a,height=.24,color=AZUL,label='Videos de caídas' if i==0 else '')
        ax.barh(i+.15,b,height=.24,color=VERDE,label='Imágenes de armas' if i==0 else '')
        ax.text(a+.5,i-.15,str(a),va='center',color=TINTA);ax.text(b+.5,i+.15,str(b),va='center',color=TINTA)
    ax.set_yticks(range(3),names);ax.set_xlim(0,42);ax.legend(loc='upper left',bbox_to_anchor=(0,1.23),ncol=2,frameon=False)
    ax.set_xlabel('Archivos');barras(ax);guardar(fig,'13_integral_particiones','Fuente: manifiestos. GMDCSA24 separado por sujeto; armas sintéticas por imagen.')
    audio=leer('sesa_resultado.json')['metricas']['test']
    fig,ax=base('Piloto acústico: matriz de confusión','Test SESA · 105 clips · umbral 0,60',figsize=(7.6,4.8))
    import numpy as np
    a=np.array([[audio['VN'],audio['FP']],[audio['FN'],audio['VP']]])
    ax.imshow(a,cmap='Blues',vmin=0,vmax=85)
    ax.set_xticks([0,1],['Sin alarma','Alarma']);ax.set_yticks([0,1],['Negativo','Disparo'])
    ax.set_xlabel('Predicción');ax.set_ylabel('Etiqueta real')
    for (i,j),n in np.ndenumerate(a):ax.text(j,i,str(n),ha='center',va='center',fontweight='bold',fontsize=24,color='white' if n>45 else TINTA)
    fig.subplots_adjust(left=.27,right=.87,bottom=.19,top=.75)
    guardar(fig,'14_audio_matriz','Fuente: informe SESA medido localmente; no evalúa audio continuo.')
if __name__=='__main__':main()
