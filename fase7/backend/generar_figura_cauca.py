"""Visualización de los datos de caída reales preparados, no métricas inventadas."""
from generar_figuras_informe import base,guardar,leer,AZUL,VERDE,GRIS,TINTA,barras
import numpy as np
def main():
 s=leer('cauca_preparacion.json')
 fig,ax=base('CAUCAFall: particiones por sujeto','100 videos · 10 participantes · conjunto balanceado por clase')
 x=np.arange(3)
 for j,(k,l,c) in enumerate([('1','Caídas',AZUL),('0','Actividades normales',VERDE)]):
  v=[s['por_clase'][q][k] for q in ['train','val','test']]
  pos=x+(-.18 if j==0 else .18);ax.bar(pos,v,.32,label=l,color=c)
  for p,n in zip(pos,v):ax.text(p,n+.6,str(n),ha='center',color=TINTA)
 ax.set_xticks(x,['Train S01–S06','Val S07–S08','Test S09–S10']);ax.set_ylabel('Videos');ax.set_ylim(0,38);ax.legend(frameon=False)
 fig.subplots_adjust(left=.14,right=.94,bottom=.2,top=.73)
 guardar(fig,'22_cauca_particiones','Fuente: manifiesto CAUCAFall v5, partición estricta por participante.')
 fig,ax=base('CAUCAFall: almacenamiento','Conversión H.264 sin reducir resolución, FPS o número de cuadros')
 vals=[s['bytes_original']/1e6,s['bytes_final']/1e6]
 ax.barh(['Original','Optimizado'],vals,color=[GRIS,AZUL],height=.48)
 for i,n in enumerate(vals):ax.text(n+2,i,f'{n:.2f} MB'.replace('.',','),va='center',fontweight='bold',color=TINTA)
 ax.set_xlim(0,max(vals)*1.24);ax.set_xlabel('Megabytes');barras(ax)
 fig.subplots_adjust(left=.23,right=.85,bottom=.2,top=.73)
 guardar(fig,'23_cauca_compresion','Fuente: tamaños verificados por clip. SSIM medido a resolución original.')
if __name__=='__main__':main()
