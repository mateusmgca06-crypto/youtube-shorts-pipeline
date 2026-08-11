import json
from typing import Optional

from src.config import get_env
from src.utils import setup_logger

logger = setup_logger('llm_analyzer', 'llm_analyzer.log')

_groq_client = None


def _get_groq_client():
    global _groq_client
    if _groq_client is None:
        from groq import Groq
        api_key = get_env('GROQ_API_KEY', required=True)
        _groq_client = Groq(api_key=api_key)
    return _groq_client


def find_highlights(transcription: dict, num_highlights: int = 8) -> list[dict]:
    logger.info('Analisando transcrição para encontrar %d destaques', num_highlights)

    segments = transcription.get('segments', [])
    if not segments:
        raise ValueError('Transcrição não contém segmentos para análise')

    transcript_text = chr(10).join(
        f'[{s["start"]:.2f} - {s["end"]:.2f}] {s["text"]}' for s in segments
    )

    prompt = (
        'Você é um especialista em conteúdo viral para YouTube Shorts.\n'
        'Analise a transcrição abaixo e identifique os 5 a 10 momentos mais virais.\n'
        'Cada momento deve ser curto (15 a 60 segundos), impactante e com alto potencial de engajamento.\n'
        'Responda EXCLUSIVAMENTE com um JSON válido no formato:\n'
        '{"highlights": [{"start": <float>, "end": <float>, "resumo_curto": "<str>", "titulo_sugerido": "<str>"}]}\n\n'
        f'Número de destaques solicitado: {num_highlights}\n'
        'Transcrição:\n'
        f'{transcript_text}\n'
    )

    try:
        client = _get_groq_client()
        response = client.chat.completions.create(
            model='llama-3.3-70b-versatile',
            messages=[
                {'role': 'system', 'content': 'Você sempre responde com JSON válido.'},
                {'role': 'user', 'content': prompt},
            ],
            temperature=0.7,
            max_tokens=2000,
            response_format={'type': 'json_object'},
        )
    except Exception as e:
        logger.exception('Erro na chamada à API Groq: %s', e)
        raise

    content = response.choices[0].message.content or ''
    logger.debug('Resposta bruta do LLM: %s', content)

    try:
        parsed = json.loads(content)
    except json.JSONDecodeError as e:
        logger.exception('Falha ao parsear JSON do LLM: %s', e)
        raise ValueError('Resposta do LLM não é um JSON válido') from e

    highlights = parsed.get('highlights', [])
    if not highlights:
        raise ValueError('LLM não retornou destaques')

    highlights = highlights[:num_highlights]
    logger.info('Destaques encontrados: %d', len(highlights))
    return highlights


def analyze_transcription(transcription: dict) -> dict:
    logger.info('Executando análise completa da transcrição')
    highlights = find_highlights(transcription)
    return {'highlights': highlights, 'total_segments': len(transcription.get('segments', []))}
