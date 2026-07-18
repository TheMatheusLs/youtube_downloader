# Backlog

Ideias e pendências, mais ou menos por ordem de utilidade.

## Próximos

- [ ] **Playlists** — hoje `noplaylist: True` força o download de um vídeo só, mesmo em URL de
  playlist. Adicionar `--playlist` (e `--playlist-items 1-10`) para baixar cursos inteiros.
- [ ] **Qualidade acima de 360p em vídeos com SABR** — o cliente `android` só devolve o formato
  progressivo 18 (360p). Recuperar 720p/1080p nesses vídeos exige cookies autenticados e,
  possivelmente, PO tokens. Investigar `--extractor-args youtube:po_token`.
- [ ] **Legendas** — `--subs [idioma]` para baixar/embutir legendas, incluindo as automáticas.
- [ ] **Metadados duplicados** — `writeinfojson` do yt-dlp gera um `.info.json` completo e ainda
  gravamos um `{id}.json` resumido. Decidir por um dos dois.
- [ ] **Pular o que já existe** — checar o arquivo de destino antes de baixar, para reexecutar um
  `urls.txt` grande sem refazer trabalho.

## Talvez

- [ ] **Downloads em paralelo** — hoje as URLs são sequenciais (fragmentos é que são paralelos).
  Exigiria repensar a barra de progresso; ver `tqdm` com `position=`.
- [ ] **Template de nome de arquivo** — expor `--output-template` em vez do `%(title)s.%(ext)s` fixo.
- [ ] **Container configurável** — `--container mkv|mp4|webm`; hoje é sempre MP4.
- [ ] **Barra agregada do lote** — uma segunda barra mostrando "3/50 vídeos".
- [ ] **Recorte por tempo** — `--section 00:10:00-00:25:00` para pegar um trecho da aula.
- [ ] **Retomar lote** — registrar as URLs concluídas para continuar de onde parou após interrupção.

## Dívida técnica

- [ ] Testes cobrem montagem de opções e parsing; não há teste do caminho de download. Vale um teste
  com `YoutubeDL` mockado cobrindo `download_many()` (contagem de falhas e continuidade do lote).
- [ ] `check_dependencies()` só avisa sobre o Node.js. Se a ausência dele provar ser causa frequente
  de falha, promover a erro no modo vídeo.
