# YouTube Downloader

CLI para baixar vídeos do YouTube com [yt-dlp](https://github.com/yt-dlp/yt-dlp), com barra de
progresso em [tqdm](https://github.com/tqdm/tqdm).

- Vídeos públicos **e não listados** (basta a URL — vídeos privados exigem login, ainda não suportado)
- **Aulas longas**: retoma downloads interrompidos, faz retry de fragmentos e baixa 4 fragmentos em paralelo
- Modo **vídeo+áudio** (MP4) ou **somente áudio** (MP3)
- Escolha de **qualidade** de vídeo e de **bitrate** do MP3
- Entrada por **URL(s)** na linha de comando ou por **arquivo .txt**
- Uma falha não derruba o lote: o resumo final lista o que deu errado

## Pré-requisitos

- Python 3.12+
- [Poetry](https://python-poetry.org/)
- [FFmpeg](https://www.gyan.dev/ffmpeg/builds/) no `PATH` — obrigatório para juntar vídeo+áudio e gerar MP3
- [Node.js](https://nodejs.org/) no `PATH` — opcional, mas recomendado: o YouTube usa desafios em
  JavaScript e sem o Node alguns vídeos falham

No Windows, via winget:

```powershell
winget install Gyan.FFmpeg
winget install OpenJS.NodeJS
```

## Instalação

```powershell
git clone https://github.com/TheMatheusLs/youtube_downloader.git
cd youtube_downloader
poetry install
```

## Uso

Coloque as URLs entre aspas: sem elas, o PowerShell interpreta o `&` de links como `...&t=30s`.

```powershell
# Um vídeo, melhor qualidade disponível
poetry run youtube-downloader "https://www.youtube.com/watch?v=jNQXAC9IVRw"

# Vários vídeos de uma vez
poetry run youtube-downloader "https://youtu.be/ID_1" "https://youtu.be/ID_2"

# Lista de URLs em arquivo
poetry run youtube-downloader --file urls.txt

# Somente áudio, MP3 320 kbps
poetry run youtube-downloader --file urls.txt --audio-only --audio-quality 320

# Vídeo limitado a 720p, salvando em outra pasta
poetry run youtube-downloader "https://youtu.be/ID_1" --quality 720 --output D:\Aulas
```

### Opções

| Opção | Valores | Padrão | Descrição |
| --- | --- | --- | --- |
| `URL...` | — | — | Uma ou mais URLs (posicional) |
| `-f`, `--file` | caminho | — | Arquivo `.txt` com uma URL por linha |
| `-a`, `--audio-only` | flag | desligado | Baixa só o áudio e converte para MP3 |
| `-q`, `--quality` | `best`, `1080`, `720`, `480`, `360` | `best` | Resolução máxima do vídeo |
| `--audio-quality` | `320`, `192`, `128` | `192` | Bitrate do MP3 em kbps |
| `-o`, `--output` | caminho | `./downloads` | Diretório de destino |
| `--no-metadata` | flag | desligado | Não grava o `.json` de metadados |
| `--player-client` | lista | `default,android` | Clientes de player do YouTube |
| `--cookies-from-browser` | navegador | — | Usa cookies do navegador |
| `--cookies` | caminho | — | Usa um `cookies.txt` exportado |

O arquivo de URLs aceita comentários e linhas em branco:

```text
# Módulo 1
https://www.youtube.com/watch?v=ID_1

# Módulo 2
https://www.youtube.com/watch?v=ID_2
```

### Arquivos gerados

Cada download vira `ID - Título.mp4` (ou `.mp3`), mais um `.json` de mesmo nome com título, canal,
duração, visualizações e URL. O ID na frente evita que vídeos de mesmo título se sobrescrevam.

Em URL de playlist, só o vídeo indicado é baixado; playlists inteiras ainda não são suportadas.

### "This video is not available" em vídeo que abre no navegador

Os clientes de player padrão do YouTube às vezes só devolvem streams protegidos por DRM — ou sem
URL, por causa do experimento SABR — e o yt-dlp reporta o vídeo como indisponível mesmo ele estando
acessível e apenas *não listado*. Por isso o padrão já é `default,android`: o cliente `android`
costuma devolver um formato progressivo utilizável.

Se ainda falhar, force só o android:

```powershell
poetry run youtube-downloader URL --player-client android
```

Duas consequências práticas: esse formato costuma ser **360p** (pedir `--quality 1080` não cria
qualidade que o cliente não oferece), e vídeos que exigem **login** continuam precisando de cookies:

```powershell
poetry run youtube-downloader URL --cookies-from-browser firefox
poetry run youtube-downloader URL --cookies cookies.txt
```

No Windows, ler cookies do Chrome/Edge costuma falhar: o Chrome 127+ usa App-Bound Encryption
(erro `Failed to decrypt with DPAPI`) e o Edge precisa estar fechado. O caminho confiável é exportar
um `cookies.txt` com uma extensão de navegador e usar `--cookies`.

### Código de saída

`0` se tudo baixou; `1` se ao menos uma URL falhou (útil em scripts e CI).

## Desenvolvimento

```powershell
poetry run pytest          # testes (sem rede)
poetry run ruff check src tests
poetry run mypy src
```

## Uso responsável

Baixe apenas conteúdo seu, com licença livre ou com autorização do autor, e respeite os
[Termos de Serviço do YouTube](https://www.youtube.com/t/terms). Projeto sem vínculo com o YouTube.

## Licença

[MIT](LICENSE).
