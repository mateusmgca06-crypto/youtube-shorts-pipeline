import json
from typing import Optional

from src.config import get_env
from src.utils import setup_logger

logger = setup_logger('metadata_generator', 'metadata_generator.log')

_groq_client = None


def _get_groq_client():
    global _groq_client
    if _groq_client is None:
        from groq import Groq
        api_key = get_env('GROQ_API_KEY', required=True)
        _groq_client = Groq(api_key=api_key)
    return _groq_client


def generate_metadata(highlight: dict, transcription_context: str) -> dict:
    logger.info('Gerando metadados para o destaque: %s', highlight.get('titulo_sugerido', 'sem título'))

    prompt = (
        'Você é um especialista em otimização de YouTube Shorts.\n'
        'Com base no destaque abaixo, gere metadados que maximizem cliques e engajamento.\n'
        'Regras:\n'
        '- Título (max 100 caracteres): hook forte nos primeiros 3 segundos, use emoção ou curiosidade.\n'
        '- Descrição (max 5000 caracteres): resumo rápido + call to action claro.\n'
        '- Tags: 5 a 10 tags relevantes separadas por vírgula.\n'
        'Responda EXCLUSIVAMENTE com JSON válido no formato:\n'
        '{ titulo: <str>, descricao: <str>, tags: [<str>, ...]}\n\n'
        f'Destaque: {json.dumps(highlight, ensure_ascii=False)}\n'
        f'Contexto: {transcription_context[:1000]}'
    )

    try:
        client = _get_groq_client()
        response = client.chat.completions.create(
            model='llama-3.3-70b-versatile',
            messages=[
                {'role': 'system', 'content': 'Você sempre responde com JSON válido.'},
                {'role': 'user', 'content': prompt},
            ],
            temperature=0.8,
            max_tokens=1000,
            response_format={'type': 'json_object'},
        )
    except Exception as e:
        logger.exception('Erro na geração de metadados: %s', e)
        raise

    content = response.choices[0].message.content or ''
    logger.debug('Resposta bruta de metadados: %s', content)

    try:
        metadata = json.loads(content)
    except json.JSONDecodeError as e:
        logger.exception('Falha ao parsear JSON de metadados: %s', e)
        raise ValueError('Resposta de metadados não é um JSON válido') from e

    metadata.setdefault('titulo', 'Sem título')
    metadata.setdefault('descricao', '')
    metadata.setdefault('tags', [])

    logger.info('Metadados gerados. Título: %s', metadata['titulo'])
    return metadata
