"""Tablero de monitoreo con diseño nativo, vistas y navegación. Render Pillow + NumPy."""
from functools import lru_cache
from pathlib import Path
from datetime import datetime

ANCHO,ALTO=1280,720
NAV=((566,18,690,51,"vivo","En directo"),(698,18,818,51,"analisis","Análisis"),
     (826,18,950,51,"comparar","Comparar"),(958,18,1085,51,"historial","Historial"))
MINI=(610,381,854,552)
PAG_ANT=(634,529,726,561);PAG_SIG=(738,529,854,561)
BG="#0C111D";PANEL="#121C2C";PANEL2="#19273A";LINE="#29394E";TXT="#F1F5FB";MUTED="#A7B8CD"
COL={"alto":"#FF6978","aviso":"#FFCB72","neutro":"#A7B8CD","info":"#62D7C7","ok":"#62D7C7"}
def dentro(x,y,r):return r[0]<=x<=r[2] and r[1]<=y<=r[3]


class ControlVista:
    def __init__(self):
        self.modo="vivo";self.pagina=0;self.revision=0
    def elegir(self,modo):
        if modo not in {"vivo","analisis","comparar","historial"}:return False
        if self.modo!=modo:
            self.modo=modo;self.pagina=0;self.revision+=1
        return True
    def click(self,x,y):
        for a,b,c,d,modo,_ in NAV:
            if dentro(x,y,(a,b,c,d)):return self.elegir(modo)
        if self.modo=="vivo" and dentro(x,y,MINI):return self.elegir("analisis")
        if self.modo=="historial":
            if dentro(x,y,PAG_ANT):self.pagina=max(0,self.pagina-1);self.revision+=1;return True
            if dentro(x,y,PAG_SIG):self.pagina+=1;self.revision+=1;return True
        if self.modo!="historial" and dentro(x,y,(20,572,866,699)):return self.elegir("historial")
        return False
    def tecla(self,key):
        if key in (ord("a"),ord("A")):return self.elegir("analisis")
        if key in (ord("v"),ord("V")):return self.elegir("vivo")
        if key in (ord("b"),ord("B")):return self.elegir("comparar")
        if key in (ord("h"),ord("H")):return self.elegir("historial")
        if key==27 and self.modo!="vivo":return self.elegir("vivo")
        if key==ord("[") and self.modo=="historial":
            self.pagina=max(0,self.pagina-1);self.revision+=1;return True
        if key==ord("]") and self.modo=="historial":
            self.pagina+=1;self.revision+=1;return True
        return False


@lru_cache(maxsize=24)
def fuente(size,bold=False):
    from PIL import ImageFont
    nombres=["C:/Windows/Fonts/segoeuib.ttf" if bold else "C:/Windows/Fonts/segoeui.ttf",
             "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf" if bold else "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
             "DejaVuSans-Bold.ttf" if bold else "DejaVuSans.ttf"]
    for p in nombres:
        try:return ImageFont.truetype(p,size)
        except OSError:continue
    return ImageFont.load_default(size=size)

def texto_recortado(texto,font,max_w):
    texto=str(texto)
    if font.getlength(texto)<=max_w:return texto
    while texto and font.getlength(texto+"…")>max_w:texto=texto[:-1]
    return texto+"…"

def envolver(texto,font,max_w,max_lines=2):
    words=str(texto).split();lines=[];actual=""
    for w in words:
        candidato=(actual+" "+w).strip()
        if font.getlength(candidato)>max_w and actual:
            lines.append(actual);actual=w
        else:actual=candidato
    if actual:lines.append(actual)
    if len(lines)>max_lines:lines=lines[:max_lines-1]+[" ".join(lines[max_lines-1:])]
    return [texto_recortado(x,font,max_w) for x in lines]

def hora_local(s):
    try:return datetime.fromisoformat(s).astimezone().strftime("%H:%M:%S")
    except (ValueError,TypeError):return "--:--:--"


class Tablero:
    def __init__(self,control=None):
        self.control=control or ControlVista()
        self._base=None;self._clave=None;self._cuando=-100.

    def _texto(self,d,xy,txt,size=15,color=TXT,bold=False,max_w=None):
        f=fuente(size,bold)
        d.text(xy,texto_recortado(txt,f,max_w) if max_w else str(txt),font=f,fill=color)

    def _lineas(self,d,xy,txt,size,color,max_w,n=2,bold=False):
        f=fuente(size,bold)
        for i,line in enumerate(envolver(txt,f,max_w,n)):d.text((xy[0],xy[1]+i*(size+3)),line,font=f,fill=color)

    @staticmethod
    def _rect(d,r,fill,outline=None,radius=10):
        d.rounded_rectangle(r,radius=radius,fill=fill,outline=outline,width=1)

    def _notificacion(self,d,r,item,compacta=False):
        x,y,x2,y2=r;color=COL.get(item.get("nivel"),MUTED)
        self._rect(d,r,PANEL2,LINE,10);d.rounded_rectangle((x+5,y+7,x+9,y2-7),radius=2,fill=color)
        self._texto(d,(x+17,y+7),item.get("titulo","Indicio"),14,color,True,max_w=x2-x-100)
        self._texto(d,(x2-72,y+8),hora_local(item.get("hora_utc")),11,MUTED)
        self._lineas(d,(x+17,y+28),item.get("detalle",""),12,MUTED,x2-x-29,1 if compacta else 2)

    def _crear_base(self,datos,alertas,toast):
        from PIL import Image,ImageDraw
        img=Image.new("RGB",(ANCHO,ALTO),BG);d=ImageDraw.Draw(img)
        self._rect(d,(20,16,60,56),"#1D554F",radius=10)
        self._texto(d,(25,25),"SCV",14,"#C3FFF0",True)
        self._texto(d,(72,15),"Seguridad con Visión",22,TXT,True)
        self._texto(d,(73,42),"Centro de monitoreo  •  Fase 8",12,MUTED)
        for a,b,c,e,modo,label in NAV:
            sel=self.control.modo==modo;self._rect(d,(a,b,c,e),"#224D52" if sel else PANEL,LINE,8)
            self._texto(d,(a+11,b+8),label+(f" ({len(alertas)})" if modo=="historial" else ""),13,TXT if sel else MUTED,sel,max_w=c-a-17)
        self._rect(d,(1095,18,1260,51),"#183F39" if datos["video"] else "#49352A",radius=8)
        self._texto(d,(1105,27),"● "+("EN DIRECTO" if datos["video"] and not datos.get("archivo") else "CLIP" if datos["video"] else "SIN SEÑAL"),13,"#76E5BC" if datos["video"] else "#FFCB72",True,max_w=145)
        self._texto(d,(24,64),f"Video {datos.get('fps_video',0):.1f} FPS  ·  IA {datos.get('fps_ia',0):.1f} FPS  ·  Perfil {datos.get('perfil','')}",13,MUTED)
        f=datos.get("facial") or {}
        rend=datos.get("rendimiento") or {}
        info=(f"Rostros (anónimo): {f['rostros']}" if f.get("rostros") is not None else "Facial: "+f.get("estado","desactivado")) if f.get("estado") not in (None,"desactivado") else ""
        if rend.get("inferencia_ms") is not None:info+=("  ·  " if info else "")+f"IA {rend['inferencia_ms']:.0f} ms | recepción→resultado {rend['latencia_s']:.2f}s"
        self._texto(d,(400,64),info,12,MUTED,max_w=465)
        self._texto(d,(890,64),"ESTADO DE DETECCIÓN",14,TXT,True)
        self._rect(d,(20,84,866,564),PANEL,LINE,13)
        # Los marcos de video se rellenan después, sin volver a dibujar el panel por cada cuadro.
        if self.control.modo=="historial":
            self._texto(d,(39,99),"Notificaciones de esta sesión",20,TXT,True)
            self._texto(d,(39,127),"Eventos experimentales • hora local • revisar evidencia",13,MUTED)
            max_p=max(0,(len(alertas)-1)//5);self.control.pagina=min(self.control.pagina,max_p)
            porcion=alertas[self.control.pagina*5:self.control.pagina*5+5]
            for i,item in enumerate(porcion):
                self._notificacion(d,(37,151+i*73,850,218+i*73),item)
            if not porcion:self._texto(d,(40,180),"Aún no hay notificaciones.",18,MUTED)
            self._texto(d,(42,539),f"Página {self.control.pagina+1} de {max_p+1}",13,MUTED)
            for r,l in [(PAG_ANT,"Anterior"),(PAG_SIG,"Siguiente")]:
                self._rect(d,r,PANEL2,LINE,7);self._texto(d,(r[0]+10,r[1]+8),l,13,TXT,True)
        else:
            nom={"vivo":"Vista en directo","analisis":"Vista analizada · último fotograma","comparar":"Comparación · directo / análisis"}[self.control.modo]
            self._texto(d,(36,96),nom,16,TXT,True,max_w=530)
            self._texto(d,(620,100),"A análisis  ·  V volver  ·  B comparar",11,MUTED,max_w=235)
        self._rect(d,(20,573,866,698),PANEL,LINE,12)
        self._texto(d,(36,583),"Notificaciones recientes",16,TXT,True)
        self._texto(d,(707,585),"Ver historial  ›",13,"#62D7C7",True)
        if alertas:
            for i,item in enumerate(alertas[:2]):
                x=34+i*412
                self._notificacion(d,(x,611,x+400,686),item)
        else:
            self._texto(d,(36,621),"Sin nuevos avisos en esta sesión.",14,MUTED)
            self._texto(d,(36,644),"Las predicciones requieren revisión humana.",12,MUTED)
        cards=datos.get("cards",[])
        for i,c in enumerate(cards[:7]):
            y=84+i*86;color=COL.get(c.get("nivel"),MUTED)
            self._rect(d,(882,y,1260,y+78),PANEL,LINE,11)
            d.rounded_rectangle((890,y+9,894,y+68),radius=2,fill=color)
            self._texto(d,(905,y+8),c["titulo"],12,MUTED,True,max_w=342)
            self._texto(d,(905,y+26),c["estado"],16,color,True,max_w=340)
            self._lineas(d,(905,y+49),c["detalle"],11,MUTED,340,2)
        self._texto(d,(24,704),"Experimental · No confirma delitos, no despacha emergencias.   F pantalla completa • Q salir",11,MUTED)
        self._texto(d,(889,696),"H historial · Esc volver",11,MUTED)
        return img

    def _video(self,img,rect,frame,etiqueta=None):
        from PIL import Image,ImageDraw
        x,y,x2,y2=rect;d=ImageDraw.Draw(img)
        self._rect(d,rect,"#080D15",LINE,8)
        if frame is None:
            self._texto(d,(x+15,y+25),"Sin fotograma reciente",16,MUTED,True,max_w=x2-x-30)
            return
        # ndarray BGR -> RGB; la operación no escribe en la imagen original.
        im=Image.fromarray(frame[:,:,::-1])
        im.thumbnail((x2-x-4,y2-y-4),Image.Resampling.BILINEAR)
        # thumbnail no amplía: ampliar manteniendo proporción cuando la fuente es pequeña.
        fac=min((x2-x-4)/im.width,(y2-y-4)/im.height)
        if fac>1.01:im=im.resize((max(1,round(im.width*fac)),max(1,round(im.height*fac))),Image.Resampling.BILINEAR)
        img.paste(im,(x+(x2-x-im.width)//2,y+(y2-y-im.height)//2))
        if etiqueta:
            d=ImageDraw.Draw(img);self._rect(d,(x+8,y+8,min(x2-8,x+235),y+32),"#17283B",radius=5)
            self._texto(d,(x+15,y+13),etiqueta,12,TXT,True,max_w=min(x2-x-25,210))

    def render(self,datos,vivo,analizado,alertas,toast,ahora):
        import numpy as np
        from PIL import ImageDraw
        clave=(self.control.revision,bool(datos["video"]),alertas[0]["id"] if alertas else None,
               bool(toast),self.control.modo)
        if self._base is None or clave!=self._clave or ahora-self._cuando>=.35:
            self._base=self._crear_base(datos,alertas,toast);self._clave=clave;self._cuando=ahora
        img=self._base.copy();modo=self.control.modo
        edad=datos.get("edad_analisis")
        age=f"Analizado hace {edad:.1f} s" if edad is not None else "Análisis no disponible"
        if modo=="vivo":
            self._video(img,(34,120,852,550),vivo,"EN DIRECTO" if not datos.get("archivo") else "CLIP")
            if vivo is not None and datos.get("contexto_texto"):
                d=ImageDraw.Draw(img);self._rect(d,(45,154,842,179),"#17283B",radius=5)
                self._texto(d,(53,160),datos["contexto_texto"],12,TXT,max_w=780)
            d=ImageDraw.Draw(img);self._rect(d,MINI,"#23384B",LINE,9)
            self._texto(d,(620,389),"Vista analizada",13,TXT,True)
            self._video(img,(619,413,845,525),analizado)
            d=ImageDraw.Draw(img);self._texto(d,(619,532),age,11,MUTED,max_w=145)
            self._texto(d,(788,531),"Ampliar ›",11,"#75DCCF",True)
        elif modo=="analisis":
            self._video(img,(34,120,852,550),analizado,age)
        elif modo=="comparar":
            self._video(img,(34,120,435,550),vivo,"EN DIRECTO" if not datos.get("archivo") else "CLIP")
            self._video(img,(448,120,852,550),analizado,age)
        # Resaltar avisos nuevos sin sustituir ni ocultar completamente el video.
        if toast and modo!="historial":
            d=ImageDraw.Draw(img)
            self._rect(d,(40,183,502,218),"#263448",COL.get(toast.get("nivel"),MUTED),8)
            self._texto(d,(50,192),"NUEVO: "+toast.get("titulo",""),14,COL.get(toast.get("nivel"),TXT),True,max_w=442)
        return np.asarray(img)[:,:,::-1].copy()
