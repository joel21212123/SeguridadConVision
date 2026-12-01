"""Grounding DINO oficial descargado: inferencia local, sin codigo remoto."""
from pathlib import Path

import torch
from transformers import AutoConfig, AutoModelForZeroShotObjectDetection, AutoProcessor

from criterios_armas import tipo_indicio

MODELO_ID = 'IDEA-Research/grounding-dino-tiny'
REVISION = 'a2bb814dd30d776dcf7e30523b00659f4f141c71'
PROMPT = ('a person. a computer mouse. a hair comb. over-ear headphones. an electric fan. '
          'a cell phone. a remote control. a handgun. a rifle. a shotgun. a knife. a machete.')
PROMPT_ARMAS = ('a pistol. a rifle. a shotgun. a kitchen knife. a machete. '
                'a computer mouse. a hair comb. a cell phone. a remote control.')


class DetectorDino:
    def __init__(self):
        if not torch.cuda.is_available():
            raise RuntimeError('Esta prueba esta configurada para la NVIDIA; CUDA no esta disponible')
        carpeta = Path(__file__).resolve().parent.parent / 'modelos/grounding-dino-tiny'
        if not (carpeta/'model.safetensors').exists():
            raise FileNotFoundError('Falta descargar Grounding DINO en modelos/grounding-dino-tiny')
        config = AutoConfig.from_pretrained(carpeta, local_files_only=True, trust_remote_code=False)
        config.disable_custom_kernels = True  # Evita compiladores/extensiones CUDA en Windows.
        self.procesador = AutoProcessor.from_pretrained(carpeta, local_files_only=True,
            trust_remote_code=False, size={'shortest_edge':640, 'longest_edge':960})
        self.modelo = AutoModelForZeroShotObjectDetection.from_pretrained(carpeta,
            config=config, local_files_only=True, trust_remote_code=False,
            use_safetensors=True, dtype=torch.float32).to('cuda').eval()

    @torch.inference_mode()
    def detectar(self, imagen, umbral=.35, prompt=PROMPT):
        entradas = self.procesador(images=imagen, text=prompt, return_tensors='pt').to('cuda')
        for clave, valor in entradas.items():
            if torch.is_floating_point(valor):
                entradas[clave] = valor.to(dtype=torch.float32)
        salidas = self.modelo(**entradas)
        resultado = self.procesador.post_process_grounded_object_detection(salidas,
            entradas.input_ids, threshold=umbral, text_threshold=.25,
            target_sizes=[(imagen.height,imagen.width)])[0]
        detecciones = []
        for caja,confianza,etiqueta in zip(resultado['boxes'].cpu().tolist(),
                resultado['scores'].cpu().tolist(), resultado['text_labels']):
            detecciones.append(dict(clase=etiqueta,confianza=confianza,xyxy=caja,
                                   indicio=tipo_indicio(etiqueta)))
        return detecciones
