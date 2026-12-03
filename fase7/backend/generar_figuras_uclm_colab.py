"""Resultados UCLM medidos en Colab."""
from generar_figuras_informe import base,guardar,leer,AZUL,VERDE,MORADO,TINTA
from pathlib import Path
import numpy as np,csv
def main():
 r=leer('uclm_colab_informe.json')
 fig,ax=base('UCLM: detecciones y errores','Alarma por cuadro y por grabación muestreada (4 cuadros)')
 names=['Cuadros (104)','Grabaciones (26)'];x=np.arange(2)
 for j,(k,l,c) in enumerate([('VP','VP',VERDE),('FN','FN','#B65044'),('FP','FP',MORADO),('VN','VN',AZUL)]):
  y=[r[s][k] for s in ['test_cuadros','test_grabaciones_muestreadas']]
  pos=x+(j-1.5)*.18;ax.bar(pos,y,.16,label=l,color=c)
  for p,n in zip(pos,y):ax.text(p,n+.6,str(n),ha='center',color=TINTA)
 ax.set_xticks(x,names);ax.set_ylabel('Archivos');ax.set_ylim(0,46);ax.legend(loc='upper right',frameon=False,ncol=4)
 fig.subplots_adjust(left=.14,right=.94,bottom=.2,top=.73)
 guardar(fig,'19_uclm_colab_errores','Fuente: predicciones individuales; grabación muestreada no equivale a video continuo.')
 fig,ax=base('UCLM: generalización por sujeto','Recall de alarma por cuadro · los sujetos de test no fueron usados para entrenar')
 vals=[r['test_por_sujeto'][k]['recall']*100 for k in ['V2','V4']]
 ax.bar(['V2 (48 positivos)','V4 (16 positivos)'],vals,color=[AZUL,MORADO],width=.55)
 for i,v in enumerate(vals):ax.text(i,v+2,f'{v:.2f}%'.replace('.',','),ha='center',color=TINTA,fontweight='bold')
 ax.set_ylim(0,100);ax.set_ylabel('Sensibilidad (%)')
 fig.subplots_adjust(left=.14,right=.94,bottom=.2,top=.73)
 guardar(fig,'20_uclm_colab_sujetos','Fuente: test UCLM; sujetos, escenas y tipos de arma tienen composiciones distintas.')
 p=Path(__file__).resolve().parents[1]/'evidencias_fase7'/'uclm_colab_results.csv'
 data=list(csv.DictReader(p.open()))
 fig,ax=base('UCLM: curva de validación YOLO26','15 épocas · CPU · métricas de localización de cajas')
 for k,l,c in [('metrics/mAP50(B)','mAP50',AZUL),('metrics/mAP50-95(B)','mAP50-95',VERDE),('metrics/recall(B)','Recall cajas',MORADO)]:
  ax.plot([int(a['epoch']) for a in data],[float(a[k])*100 for a in data],label=l,color=c,marker='o',markersize=3)
 ax.set_xlabel('Época');ax.set_ylabel('Porcentaje (%)');ax.set_xticks(range(1,16));ax.set_ylim(0,100);ax.legend(frameon=False)
 fig.subplots_adjust(left=.14,right=.94,bottom=.2,top=.73)
 guardar(fig,'21_uclm_colab_validacion','Fuente: results.csv; no confundir mAP ni recall de cajas con alarma por cuadro.')
if __name__=='__main__':main()
