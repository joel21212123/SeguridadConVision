"""Visor OpenCV adaptable a la ventana, sin deformar la cámara."""
def dimensiones(origen_w, origen_h, destino_w, destino_h):
    if min(origen_w, origen_h, destino_w, destino_h) <= 0:
        raise ValueError("Dimensiones inválidas")
    escala = min(destino_w / origen_w, destino_h / origen_h)
    w = max(1, round(origen_w * escala))
    h = max(1, round(origen_h * escala))
    return w, h, (destino_w - w) // 2, (destino_h - h) // 2


def mapear_click(x,y,rect,logico_w,logico_h):
    dx,dy,w,h=rect
    if w<=0 or h<=0 or not dx<=x<dx+w or not dy<=y<dy+h:return None
    return ((x-dx)*logico_w/w,(y-dy)*logico_h/h)


class Visor:
    def __init__(self, cv2, nombre, ancho=1100, alto=750):
        self.cv2, self.nombre = cv2, nombre
        self.ancho, self.alto = ancho, alto
        self.full = False
        self._mapa=None
        self._click=None
        cv2.namedWindow(nombre, cv2.WINDOW_NORMAL | getattr(cv2, "WINDOW_FREERATIO", 0))
        cv2.resizeWindow(nombre, ancho, alto)

    def configurar_click(self,callback):
        self._click=callback
        def raton(event,x,y,flags,param):
            if event==self.cv2.EVENT_LBUTTONUP and self._mapa:
                rect,lw,lh=self._mapa
                xy=mapear_click(x,y,rect,lw,lh)
                if xy is not None:self._click(*xy)
        self.cv2.setMouseCallback(self.nombre,raton)

    def mostrar(self, frame):
        import numpy as np
        cv = self.cv2
        try:
            _,_,w,h = cv.getWindowImageRect(self.nombre)
            if w > 100 and h > 100:
                self.ancho, self.alto = min(w,1920), min(h,1080)
        except (cv.error, AttributeError):
            pass
        w,h,x,y = dimensiones(frame.shape[1],frame.shape[0],self.ancho,self.alto)
        self._mapa=((x,y,w,h),frame.shape[1],frame.shape[0])
        if frame.shape[:2]==(self.alto,self.ancho):
            cv.imshow(self.nombre,frame)
        else:
            canvas = np.zeros((self.alto,self.ancho,3),dtype=frame.dtype)
            canvas[y:y+h,x:x+w] = cv.resize(frame,(w,h),interpolation=cv.INTER_LINEAR if w>=frame.shape[1] else cv.INTER_AREA)
            cv.imshow(self.nombre,canvas)

    def tecla(self,manejar=None):
        cv = self.cv2
        key = cv.waitKey(1) & 0xFF
        if manejar and manejar(key):key=255
        if key in (ord("f"), ord("F")):
            self.full = not self.full
            try:
                cv.setWindowProperty(self.nombre, cv.WND_PROP_FULLSCREEN,
                                     cv.WINDOW_FULLSCREEN if self.full else cv.WINDOW_NORMAL)
            except cv.error:
                self.full = False
        if key in (ord("q"),ord("Q"),27):
            return False
        try:
            return cv.getWindowProperty(self.nombre, cv.WND_PROP_VISIBLE) >= 1
        except cv.error:
            return False
