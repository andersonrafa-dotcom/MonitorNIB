"""Copia os registros diários do Google Drive para a pasta registros/, em .docx.

Lê a credencial da variável de ambiente GOOGLE_CREDENCIAL (o JSON da conta de
serviço). Só baixa documentos novos ou alterados desde a última execução.
"""
import json
import os
import re
import sys
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
REGISTROS = RAIZ / "registros"
INDICE = REGISTROS / "indice.json"
API = "https://www.googleapis.com/drive/v3/files"
TIPO_DOC = "application/vnd.google-apps.document"
TIPO_DOCX = "application/vnd.openxmlformats-officedocument.wordprocessingml.document"
PADRAO_TITULO = re.compile(r"^(\d{4}-\d{2}-\d{2})\s*-\s*Registro diário", re.I)


def abrir_sessao(credencial):
    from google.auth.transport.requests import AuthorizedSession
    from google.oauth2 import service_account

    dados = service_account.Credentials.from_service_account_info(
        json.loads(credencial),
        scopes=["https://www.googleapis.com/auth/drive.readonly"],
    )
    return AuthorizedSession(dados)


def listar(sessao, pasta):
    """Devolve {data: arquivo}. Se houver dois do mesmo dia, vale o mais recente."""
    por_data, pagina = {}, None
    while True:
        parametros = {
            "q": f"'{pasta}' in parents and mimeType = '{TIPO_DOC}' and trashed = false",
            "fields": "nextPageToken, files(id, name, modifiedTime)",
            "pageSize": 1000,
            "supportsAllDrives": "true",
            "includeItemsFromAllDrives": "true",
        }
        if pagina:
            parametros["pageToken"] = pagina
        resposta = sessao.get(API, params=parametros, timeout=60)
        resposta.raise_for_status()
        corpo = resposta.json()
        for arquivo in corpo.get("files", []):
            achado = PADRAO_TITULO.match(arquivo["name"])
            if not achado:
                print(f"Ignorado, título fora do padrão: {arquivo['name']}")
                continue
            data = achado.group(1)
            atual = por_data.get(data)
            if atual:
                print(f"::warning::Há mais de um registro de {data}; uso o mais recente.")
            if not atual or arquivo["modifiedTime"] > atual["modifiedTime"]:
                por_data[data] = arquivo
        pagina = corpo.get("nextPageToken")
        if not pagina:
            return por_data


def sincronizar(sessao, pasta):
    indice = json.loads(INDICE.read_text("utf-8")) if INDICE.exists() else {}
    no_drive = listar(sessao, pasta)
    if not no_drive:
        # Lista vazia quase sempre é falta de compartilhamento. Parar aqui evita
        # apagar o arquivo inteiro do site por engano.
        sys.exit(
            "Nenhum registro encontrado. Confira se a pasta do Drive foi "
            "compartilhada com o e-mail da conta de serviço."
        )

    baixados = 0
    for data, arquivo in sorted(no_drive.items()):
        destino = REGISTROS / f"{data}.docx"
        novo = {"id": arquivo["id"], "modificado": arquivo["modifiedTime"]}
        if indice.get(data) == novo and destino.exists():
            continue
        resposta = sessao.get(
            f"{API}/{arquivo['id']}/export", params={"mimeType": TIPO_DOCX}, timeout=120
        )
        resposta.raise_for_status()
        if not resposta.content.startswith(b"PK"):
            sys.exit(f"O Drive não devolveu um .docx válido para {data}.")
        destino.write_bytes(resposta.content)
        indice[data] = novo
        baixados += 1
        print(f"Baixado: {data}")

    # O que saiu da pasta do Drive sai do site. Um .docx posto à mão em
    # registros/ não está no índice e por isso é mantido.
    for data in sorted(set(indice) - set(no_drive)):
        (REGISTROS / f"{data}.docx").unlink(missing_ok=True)
        del indice[data]
        print(f"Removido: {data}")

    INDICE.write_text(
        json.dumps(indice, ensure_ascii=False, indent=2, sort_keys=True) + "\n", "utf-8"
    )
    print(f"{baixados} registro(s) novo(s) ou alterado(s), {len(no_drive)} no total.")


if __name__ == "__main__":
    credencial = os.environ.get("GOOGLE_CREDENCIAL", "").strip()
    if not credencial:
        print("::warning::Segredo GOOGLE_CREDENCIAL ausente. O site será publicado "
              "só com os registros que já estão no repositório.")
        sys.exit(0)
    REGISTROS.mkdir(exist_ok=True)
    config = json.loads((RAIZ / "config.json").read_text("utf-8"))
    sincronizar(abrir_sessao(credencial), config["pasta_drive"])
