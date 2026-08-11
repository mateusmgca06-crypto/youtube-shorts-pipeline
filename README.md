# Pipeline de Geracao de YouTube Shorts

Pipeline 100% automatizado para gerar YouTube Shorts a partir de vídeos longos de podcast.

## Pré-requisitos

- Python 3.9+
- FFmpeg (adicione ao PATH)
- MoviePy (instalado via pip)
- Conta Groq (chave API gratuita)
- Conta Google Cloud com YouTube Data API v3 ativada

## Instalação

1. Clone ou copie o projeto para C:\Users\mateus\youtube-shorts-pipeline
2. Crie o ambiente virtual:
   `ash
   python -m venv venv
   venv\Scripts\activate
   `
3. Instale as dependências:
   `ash
   pip install -r requirements.txt
   `
4. Copie o arquivo de ambiente:
   `ash
   copy config\.env.example config\.env
   `
5. Edite config/.env e adicione sua GROQ_API_KEY
6. Baixe o client_secrets.json do Google Cloud Console e coloque em config/

## Uso

`ash
# Pipeline completo (transcrever, analisar, editar)
python main.py input/podcast.mp4 --step full

# Apenas transcrição
python main.py input/podcast.mp4 --step transcribe

# Pipeline completo com upload (privado por padrão)
python main.py input/podcast.mp4 --step full --upload

# Dry-run (testar sem efeitos colaterais)
python main.py input/podcast.mp4 --step full --dry-run
`

## Arquitetura

- src/transcriber.py - Transcrição com OpenAI Whisper
- src/llm_analyzer.py - Identificação de destaques com Groq/LLaMA
- src/video_editor.py - Corte, redimensionamento 9:16 e overlay com MoviePy
- src/metadata_generator.py - Geracao de título, descrição e tags
- src/youtube_uploader.py - Upload autenticado via OAuth2
- src/pipeline.py - Orquestrador principal

## Modelos Whisper

- ase: rápido, menor qualidade (recomendado para teste)
- small: equilíbrio velocidade/qualidade
- medium: melhor qualidade, requer mais VRAM
- large: máxima qualidade, requer GPU potente

## Solução de Problemas

- **Erro de FFmpeg**: Instale o FFmpeg e adicione ao PATH.
- **Erro de autenticação Google**: Verifique se o client_secrets.json está correto e as APIs estão ativadas.
- **Erro de fontes no MoviePy**: O sistema tentará fontes alternativas automaticamente.
- **Quota excedida no YouTube**: Aguarde 24h ou solicite aumento de quota no Google Cloud.
