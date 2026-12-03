"""Solo categoriza etiquetas de objetos; no reconoce violencia ni confirma amenazas."""
import re


def tipo_indicio(etiqueta):
    palabras = set(re.findall(r'[a-z]+', etiqueta.lower()))
    if palabras & {'handgun', 'pistol', 'revolver', 'rifle', 'shotgun', 'firearm'}:
        return 'posible_arma_de_fuego_visible'
    if palabras & {'knife', 'machete', 'dagger', 'sword'}:
        return 'posible_objeto_cortante_visible'
    return None
