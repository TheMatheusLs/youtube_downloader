# CLAUDE.md

Orientações para o Claude Code trabalhar neste repositório.

## Projeto

CLI em Python que baixa vídeos do YouTube via `yt-dlp`, com barra de progresso `tqdm`.
Suporta vídeos não listados, aulas longas, modo somente-áudio (MP3) e escolha de qualidade.

## Comandos

```powershell
poetry install                 # instala dependências
poetry run youtube-downloader --help
poetry run pytest              # testes (sem rede)
poetry run ruff check src tests
poetry run mypy src            # strict
```

Rode os três verificadores antes de considerar uma mudança pronta.

## Arquitetura

Três módulos em `src/youtube_downloader/`:

- **`config.py`** — constantes e defaults (diretório de saída, escolhas de qualidade, parâmetros de
  retry). Sem efeitos colaterais: não crie diretórios nem configure logging na importação, senão
  `--help` e os testes passam a mexer no disco.
- **`downloader.py`** — toda a lógica. `YouTubeDownloader.options()` monta o dict do yt-dlp;
  `download()` baixa uma URL; `download_many()` percorre o lote e devolve a lista de falhas.
  `_ProgressBar` traduz os `progress_hooks` do yt-dlp em barras tqdm (uma por arquivo).
- **`main.py`** — CLI fina em `argparse`: interpreta flags, junta as URLs, chama o downloader e
  converte falhas em código de saída. Nenhuma regra de download mora aqui.

## Convenções

- Nomes de flags e de código em **inglês**; mensagens ao usuário e documentação em **português**.
- `mypy` em modo strict; `ruff` com `line-length = 100`.
- Testes não podem acessar a rede — teste `options()` e o parsing de URLs, não downloads reais.
- `options()` é público de propósito, para ser testável sem instanciar o yt-dlp.

## Armadilhas conhecidas

- **`js_runtimes` / `remote_components`** em `options()` são o solver dos desafios em JavaScript do
  YouTube. Removê-los faz downloads falharem de forma intermitente e difícil de diagnosticar.
- **`player_client` inclui `android` por padrão.** Os clientes padrão do YouTube às vezes só
  devolvem streams com DRM ou sem URL (experimento SABR), e o vídeo falha como "This video is not
  available" mesmo estando acessível — inclusive vídeos apenas não listados. O `android` devolve um
  formato progressivo utilizável, normalmente 360p. Antes de culpar autenticação, teste
  `--player-client android`: quase sempre é isso, não falta de cookie.
- **`ignoreerrors: False`** é intencional: `download_many()` faz o próprio tratamento por URL para
  saber exatamente o que falhou. Ligar `ignoreerrors` faz o yt-dlp engolir o erro e o resumo final
  passa a mentir.
- **`quiet`/`noprogress`** existem para o tqdm ficar dono do terminal. Ao imprimir algo durante um
  download, use `tqdm.write()` — `print()` corrompe a barra.
- O `.venv/` tem milhares de arquivos: restrinja buscas a `src/` e `tests/`.
