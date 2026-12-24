# Monitor NIB: site dos registros diários

Este repositório publica, no GitHub Pages, os registros diários do Monitor NIB. Duas vezes por dia, às 19h47 e às 07h17 de Brasília, o GitHub lê a pasta "01 Registros diários" do Google Drive, baixa em .docx o que for novo ou tiver mudado, guarda uma cópia em `registros/` e refaz o site. O GitHub pode atrasar execuções agendadas. Cada edição tem página própria, com o texto para ler e o botão para baixar o Word.

## Passo 1: criar o repositório e enviar os arquivos

Em github.com, crie um repositório chamado, por exemplo, `monitor-nib`. Ele precisa ser público no plano gratuito, porque é só nesse caso que o GitHub Pages funciona sem custo. Na página do repositório vazio, clique em "uploading an existing file" e arraste todo o conteúdo desta pasta, sem a pasta de fora. Confirme em "Commit changes".

A pasta `.github` fica oculta no computador. No Mac, Cmd+Shift+ponto a mostra no Finder; no Windows, ative "Itens ocultos" no Explorador. Se ela não subir, use "Add file", "Create new file", digite `.github/workflows/publicar.yml` como nome e cole o conteúdo do arquivo. O ramo principal deve se chamar `main`, que é o padrão.

## Passo 2: ligar o site

No repositório, abra Settings, Pages, e em "Source" escolha "GitHub Actions". Depois abra a aba Actions, clique em "Publicar o Monitor NIB" e em "Run workflow". Em alguns minutos o site abre em `https://SEU-USUARIO.github.io/monitor-nib/`, já com as edições de 22 e 23/12/2026. A execução disparada pelo envio dos arquivos pode aparecer com erro, por ter rodado antes deste passo; isso é esperado.

## Passo 3: dar ao site acesso de leitura à pasta do Drive

Entre em console.cloud.google.com com a sua conta Google e crie um projeto. Em "APIs e serviços", "Biblioteca", procure "Google Drive API" e ative. Em "IAM e administrador", "Contas de serviço", crie uma conta de serviço, sem atribuir nenhum papel. Abra a conta criada, vá em "Chaves", "Adicionar chave", "Criar nova chave", formato JSON. O navegador baixa um arquivo.

No Google Drive, compartilhe a pasta "01 Registros diários" com o e-mail da conta de serviço, que termina em `iam.gserviceaccount.com`, como Leitor. Compartilhe só essa pasta: o robô enxerga apenas o que você compartilhar com ele.

No GitHub, abra Settings, "Secrets and variables", Actions, "New repository secret". O nome é `GOOGLE_CREDENCIAL` e o valor é o conteúdo inteiro do arquivo JSON. Nunca envie esse arquivo ao repositório, que é público. Depois de colar, apague-o do computador.

Rode de novo "Run workflow". Na etapa "Buscar registros no Google Drive" deve aparecer o total de registros encontrados.

## Como o site se comporta

Um registro alterado no Drive é baixado de novo na execução seguinte. Um registro apagado ou tirado da pasta sai do site, mas continua no histórico do repositório. Se o Drive responder com a pasta vazia, a execução para com erro e o site anterior continua no ar. Só entram documentos com título no formato "AAAA-MM-DD - Registro diário NIB".

O título, a descrição e a pasta do Drive ficam em `config.json`. As cores e as fontes ficam em `estatico/estilo.css`. O horário fica em `.github/workflows/publicar.yml`, em UTC, três horas à frente de Brasília.

## Testar no computador

Com Python 3.10 ou mais recente, rode `pip install -r requirements.txt` e `python scripts/gerar_site.py`. Depois abra `_site/index.html`.
