"""Gera o site estático em _site/ a partir dos .docx da pasta registros/."""
import calendar
import json
import re
import shutil
from datetime import date
from html import escape, unescape
from pathlib import Path

import mammoth

RAIZ = Path(__file__).resolve().parent.parent
REGISTROS = RAIZ / "registros"
SITE = RAIZ / "_site"
MESES = ("janeiro fevereiro março abril maio junho julho agosto setembro outubro "
         "novembro dezembro").split()
DIAS = ["segunda-feira", "terça-feira", "quarta-feira", "quinta-feira",
        "sexta-feira", "sábado", "domingo"]
SECOES = re.compile(r"^(leitura do dia|notícias e posicionamentos|limites d)", re.I)


def por_extenso(d):
    dia = "1º" if d.day == 1 else d.day
    return f"{dia} de {MESES[d.month - 1]} de {d.year}"


def so_texto(html):
    return re.sub(r"\s+", " ", unescape(re.sub(r"<[^>]+>", " ", html))).strip()


def ler_registro(caminho):
    with caminho.open("rb") as arquivo:
        html = mammoth.convert_to_html(arquivo).value
    html = re.sub(r"<h1>.*?</h1>", "", html, count=1, flags=re.S)  # a página tem título próprio
    html = re.sub(r'<a id="[^"]*"></a>', "", html)
    html = re.sub(r'href="(?!https?://|#|mailto:)[^"]*"', "", html)
    html = html.replace('<a href="http', '<a rel="noopener" href="http')
    html = re.sub(r"<p>(<strong>Repercussão)", r'<p class="repercussao">\1', html)

    itens = []

    def ancorar(achado):
        nivel, miolo = achado.groups()
        texto = so_texto(miolo)
        miolo = re.sub(r"</?strong>", "", miolo)
        if nivel == "2" or SECOES.match(texto):
            return f"<h{nivel}>{miolo}</h{nivel}>"
        itens.append(texto)
        return f'<h{nivel} id="item-{len(itens)}">{miolo}</h{nivel}>'

    html = re.sub(r"<h([2-4])>(.*?)</h\1>", ancorar, html, flags=re.S)
    leitura = re.search(r"<h[23]>Leitura do dia</h[23]>\s*<p>(.*?)</p>", html, re.S)
    data = date.fromisoformat(caminho.stem)
    return {"data": data, "html": html, "itens": itens, "arquivo": caminho,
            "resumo": so_texto(leitura.group(1)) if leitura else "", "texto": so_texto(html)}


def credito(config):
    """Nome do autor no cabeçalho, com link, se houver autor em config.json."""
    if not config.get("autor"):
        return ""
    nome = escape(config["autor"])
    if not config.get("autor_link"):
        return f"<span>{nome}</span>"
    return (f'<a href="{escape(config["autor_link"])}" target="_blank" '
            f'rel="noopener author">{nome}</a>')


def apoio(config):
    """Link de doação no cabeçalho, se "apoio_link" estiver em config.json."""
    link = config.get("apoio_link", "").strip()
    if not link.startswith("https://"):
        return ""
    texto = escape(config.get("apoio_texto") or "Apoie o site")
    return f'<a class="apoio" href="{escape(link)}" target="_blank" rel="noopener">{texto}</a>'


def moldura(config, titulo, descricao, corpo, raiz):
    return f"""<!doctype html>
<html lang="pt-BR">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{escape(titulo)}</title>
<meta name="description" content="{escape(descricao[:200])}">
<link rel="preconnect" href="https://fonts.googleapis.com">
<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=Archivo:wdth,wght@75..125,400..800&family=Source+Serif+4:opsz,wght@8..60,400..700&display=swap">
<link rel="stylesheet" href="{raiz}estilo.css">
</head>
<body>
<a class="pular" href="#conteudo">Ir para o conteúdo</a>
<header class="topo">
  <a class="marca" href="{raiz}index.html">{escape(config['titulo'])}</a>
  <p>{escape(config['descricao'])}</p>
  {credito(config)}
  {apoio(config)}
  <nav aria-label="Principal"><a href="{raiz}arquivo.html">Todas as edições</a></nav>
</header>
{corpo}
</body>
</html>
"""


def calendario(atual, datas, raiz):
    """Mês da edição aberta, com ligação para os dias que têm registro."""
    existentes = set(datas)
    meses = sorted({(d.year, d.month) for d in datas})
    pos = meses.index((atual.year, atual.month))

    def vizinho(indice, rotulo):
        if not 0 <= indice < len(meses):
            return "<span></span>"
        ultimo = max(d for d in datas if (d.year, d.month) == meses[indice])
        ano, mes = meses[indice]
        return (f'<a href="{raiz}edicoes/{ultimo}.html" '
                f'aria-label="{rotulo}: {MESES[mes - 1]} de {ano}">{MESES[mes - 1][:3]}</a>')

    linhas = ""
    for semana in calendar.Calendar(6).monthdatescalendar(atual.year, atual.month):
        linhas += "<tr>"
        for d in semana:
            if d.month != atual.month:
                linhas += "<td></td>"
            elif d in existentes:
                aqui = ' aria-current="page"' if d == atual else ""
                linhas += (f'<td><a href="{raiz}edicoes/{d}.html"{aqui} '
                           f'aria-label="{por_extenso(d)}">{d.day}</a></td>')
            else:
                linhas += f"<td>{d.day}</td>"
        linhas += "</tr>"
    cabecalho = "".join(f'<th scope="col" abbr="{n}">{n[0].upper()}</th>' for n in
                        ["domingo", *DIAS[:6]])
    return f"""<div class="calendario">
<div class="mes">{vizinho(pos - 1, 'Mês anterior')}<strong>{MESES[atual.month - 1]} de {atual.year}</strong>{vizinho(pos + 1, 'Mês seguinte')}</div>
<table><thead><tr>{cabecalho}</tr></thead><tbody>{linhas}</tbody></table>
</div>"""


def pagina_edicao(config, r, datas, raiz):
    d = r["data"]
    itens = "".join(f'<li><a href="#item-{i}">{escape(t)}</a></li>'
                    for i, t in enumerate(r["itens"], 1))
    sumario = f"<details open><summary>Nesta edição</summary><ol>{itens}</ol></details>" if itens else ""
    pos = datas.index(d)
    antes = (f'<a href="{raiz}edicoes/{datas[pos - 1]}.html">Edição anterior, '
             f'{por_extenso(datas[pos - 1])}</a>') if pos else "<span></span>"
    depois = (f'<a href="{raiz}edicoes/{datas[pos + 1]}.html">Edição seguinte, '
              f'{por_extenso(datas[pos + 1])}</a>') if pos + 1 < len(datas) else ""
    corpo = f"""<div class="pagina">
<main id="conteudo">
  <div class="abertura">
    <h1>{por_extenso(d)}</h1>
    <p>{DIAS[d.weekday()].capitalize()}</p>
    <a class="baixar" href="{raiz}docx/{d}-registro-nib.docx" download>Baixar em Word (.docx)</a>
  </div>
  <article>{r['html']}</article>
  <nav class="vizinhas" aria-label="Outras edições">{antes}{depois}</nav>
</main>
<aside aria-label="Navegação">
{calendario(d, datas, raiz)}
{sumario}
</aside>
</div>"""
    return moldura(config, f"{por_extenso(d)} | {config['titulo']}", r["resumo"], corpo, raiz)


def pagina_arquivo(config, registros):
    linhas = "".join(f"""<li data-texto="{escape(r['texto'].lower())}">
<h2><a href="edicoes/{r['data']}.html">{por_extenso(r['data'])}</a></h2>
<p>{escape(r['resumo'])}</p>
<a class="docx" href="docx/{r['data']}-registro-nib.docx" download aria-label="Baixar em Word a edição de {por_extenso(r['data'])}">Baixar em Word</a>
</li>""" for r in reversed(registros))
    corpo = f"""<main id="conteudo" class="arquivo">
<h1>Todas as edições</h1>
<label for="busca">Buscar no texto das edições</label>
<input id="busca" type="search" placeholder="Por exemplo: BNDES, sanção, Oreiro" autocomplete="off">
<p id="contagem" role="status"></p>
<ol class="lista">{linhas}</ol>
</main>
<script src="busca.js"></script>"""
    return moldura(config, f"Todas as edições | {config['titulo']}", config["descricao"], corpo, "")


def gerar():
    config = json.loads((RAIZ / "config.json").read_text("utf-8"))
    registros = [ler_registro(c) for c in sorted(REGISTROS.glob("????-??-??.docx"))]
    if not registros:
        raise SystemExit("Não há nenhum .docx na pasta registros/.")
    datas = [r["data"] for r in registros]

    shutil.rmtree(SITE, ignore_errors=True)
    (SITE / "edicoes").mkdir(parents=True)
    (SITE / "docx").mkdir()
    for arquivo in (RAIZ / "estatico").iterdir():
        shutil.copy(arquivo, SITE)
    for r in registros:
        shutil.copy(r["arquivo"], SITE / "docx" / f"{r['data']}-registro-nib.docx")
        (SITE / "edicoes" / f"{r['data']}.html").write_text(
            pagina_edicao(config, r, datas, "../"), "utf-8")
    (SITE / "index.html").write_text(pagina_edicao(config, registros[-1], datas, ""), "utf-8")
    (SITE / "arquivo.html").write_text(pagina_arquivo(config, registros), "utf-8")
    print(f"Site gerado com {len(registros)} edição(ões); a mais recente é {datas[-1]}.")


if __name__ == "__main__":
    gerar()
