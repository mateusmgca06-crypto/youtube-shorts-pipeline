# Como baixar e configurar o FFmpeg

Este projeto usa o FFmpeg para processar vídeos e áudios. Por padrão, o projeto espera um FFmpeg portável na pasta fmpeg/.

## Opção 1: Baixar FFmpeg portável (recomendado)

1. Acesse: https://www.gyan.dev/ffmpeg/builds/
2. Baixe o arquivo: fmpeg-release-essentials.zip
3. Extraia o conteúdo para a pasta fmpeg/ do projeto
4. O caminho final deve ficar parecido com:
   `
   ffmpeg/
   └── ffmpeg-9.0-essentials_build/
       ├── bin/
       │   ├── ffmpeg.exe
       │   ├── ffprobe.exe
       │   └── ffplay.exe
       └── ...
   `

## Opção 2: Instalar FFmpeg globalmente no Windows

Se preferir instalar o FFmpeg no sistema:

1. Baixe o instalador em: https://www.gyan.dev/ffmpeg/builds/
2. Execute o instalador e siga as instruções
3. Adicione a pasta in do FFmpeg ao PATH do sistema

## Verificação

Após configurar, teste se está funcionando:

`powershell
ffmpeg -version
`

Você deve ver a versão do FFmpeg impressa no terminal.

## Observação

Se o FFmpeg não for encontrado, o pipeline usará o FFmpeg do sistema automaticamente (se estiver no PATH). Caso contrário, algumas etapas de processamento de vídeo podem falhar.