"""Genera un token local y el SQL para autorizarlo 24 h, sin imprimir el token."""
import argparse
import hashlib
from pathlib import Path
import secrets


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--token-file',type=Path,required=True)
    a=p.parse_args()
    token=secrets.token_hex(32)
    # x impide pisar otra credencial. No se imprime el secreto.
    a.token_file.parent.mkdir(parents=True,exist_ok=True)
    with a.token_file.open('x',encoding='utf-8') as f:
        f.write(token)
    a.token_file.chmod(0o600)
    h=hashlib.sha256(token.encode()).hexdigest()
    print('Token guardado localmente. No lo subas a GitHub ni lo compartas en chats.')
    print('Ejecuta este SQL en el proyecto de entrenamiento para autorizarlo:')
    print("insert into public.training_access_grants (token_sha256,dataset_id,scope,expires_at) "
          f"values ('{h}','peleas-v1','read',now()+interval '24 hours');")
    print('Para revocarlo:')
    print(f"update public.training_access_grants set active=false where token_sha256='{h}';")


if __name__=='__main__':
    main()
