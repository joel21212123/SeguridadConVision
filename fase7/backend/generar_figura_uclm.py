"""Distribución del piloto UCLM, derivada del manifiesto."""
from generar_figuras_informe import base,guardar,leer,AZUL,VERDE,MORADO,TINTA
import numpy as np
def main():
 d=leer('uclm_preparacion.json')
 fig,ax=base('Nuevos datos de armas: UCLM','272 cuadros de 68 grabaciones actuadas · particiones por participante')
 x=np.arange(3);bottom=np.zeros(3)
 for k,l,c in [('Handgun','Pistola',AZUL),('Machine_Gun','Arma larga',MORADO),('No_Gun','Sin arma',VERDE)]:
  v=np.array([d['particiones'][s].get(k,0) for s in ['train','val','test']])
  ax.bar(x,v,bottom=bottom,label=l,color=c,width=.56)
  for i,n in enumerate(v):
   if n:ax.text(i,bottom[i]+n/2,str(n),ha='center',va='center',color='white',fontweight='bold')
  bottom+=v
 ax.set_xticks(x,['Train · V1','Val · V3','Test · V2/V4']);ax.set_ylabel('Cuadros');ax.set_ylim(0,150)
 ax.legend(loc='lower center',bbox_to_anchor=(.5,1.01),ncol=3,frameon=False);fig.subplots_adjust(left=.14,right=.92,bottom=.2,top=.73)
 guardar(fig,'18_uclm_particiones','Fuente: manifiesto de cuadros. Validación sin pistolas; grabaciones en luz alta.')
if __name__=='__main__':main()
