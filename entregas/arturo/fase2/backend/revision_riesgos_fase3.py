"""Candidatos locales para revision humana a partir de IDs temporales."""
from criterios_armas import tipo_indicio


class RevisionRiesgos:
    def __init__(self, cuadros=3, intervalo=15):
        self.cuadros = cuadros
        self.intervalo = intervalo
        self.reiniciar()

    def reiniciar(self):
        self.racha = {}
        self.emitidos = set()
        self.ultimo = None

    def actualizar(self, objetos, ahora):
        actuales = {}
        candidatos = []
        for objeto in objetos:
            tipo = tipo_indicio(objeto['clase'])
            if tipo is None:
                continue
            clave = (objeto['id'], tipo)
            actuales[clave] = self.racha.get(clave, 0) + 1
            if actuales[clave] >= self.cuadros and clave not in self.emitidos:
                candidatos.append((clave, dict(objeto, indicio=tipo, cuadros=actuales[clave])))
        self.racha = actuales
        self.emitidos.intersection_update(actuales)
        if not candidatos or (self.ultimo is not None and ahora-self.ultimo < self.intervalo):
            return []
        self.ultimo = ahora
        self.emitidos.update(clave for clave, _ in candidatos)
        return [objeto for _, objeto in candidatos]
