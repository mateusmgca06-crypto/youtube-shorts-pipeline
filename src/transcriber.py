import whisper
import json
import os
from datetime import datetime
from pathlib import Path
from typing import Optional

from src.config import TRANSCRIPTIONS_DIR, PROJECT_ROOT
from src.utils import setup_logger, save_json

logger = setup_logger('transcriber', 'transcriber.log')

_FFMPEG_DIR = PROJECT_ROOT / 'ffmpeg' / 'ffmpeg-9.0-essentials_build' / 'bin'


def _ensure_ffmpeg() -> None:
    if _FFMPEG_DIR.exists():
        ffmpeg_path = str(_FFMPEG_DIR.resolve())
        if ffmpeg_path not in os.environ.get('PATH', ''):
            os.environ['PATH'] = ffmpeg_path + os.pathsep + os.environ.get('PATH', '')
            logger.info('FFmpeg local adicionado ao PATH: %s', ffmpeg_path)
        else:
            logger.info('FFmpeg local já está no PATH')
    else:
        logger.warning('FFmpeg local não encontrado em: %s', _FFMPEG_DIR)


def transcribe(video_path: str, model: str = 'base') -> dict:
    _ensure_ffmpeg()
    video_path = Path(video_path)
    if not video_path.exists():
        raise FileNotFoundError(f'Arquivo de vídeo não encontrado: {video_path}')

    logger.info('Iniciando transcrição do vídeo: %s', video_path.name)
    logger.info('Carregando modelo Whisper: %s', model)

    try:
        model_obj = whisper.load_model(model)
    except Exception as e:
        logger.exception('Falha ao carregar modelo Whisper: %s', e)
        raise

    try:
        logger.info('Executando transcrição...')
        result = model_obj.transcribe(str(video_path))
    except Exception as e:
        logger.exception('Erro durante a transcrição: %s', e)
        raise

    segments = []
    for seg in result.get('segments', []):
        segments.append({
            'text': seg.get('text', '').strip(),
            'start': float(seg.get('start', 0.0)),
            'end': float(seg.get('end', 0.0)),
        })

    transcription = {
        'segments': segments,
        'language': result.get('language', 'unknown'),
    }

    timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
    output_path = TRANSCRIPTIONS_DIR / f'{video_path.stem}_{timestamp}.json'
    save_json(transcription, output_path)

    logger.info('Transcrição salva em: %s', output_path)
    logger.info('Transcrição concluída. Idioma: %s, Segmentos: %d', transcription['language'], len(segments))

    return transcription


def load_transcription(json_path: str) -> dict:
    path = Path(json_path)
    if not path.exists():
        raise FileNotFoundError(f'Arquivo de transcrição não encontrado: {path}')
    logger.info('Carregando transcrição de: %s', path)
    import json as _json
    with open(path, 'r', encoding='utf-8') as f:
        return _json.load(f)
