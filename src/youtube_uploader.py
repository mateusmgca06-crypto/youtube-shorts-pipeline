import os
from pathlib import Path
from typing import Optional

from src.config import get_env
from src.utils import setup_logger

logger = setup_logger('youtube_uploader', 'youtube_uploader.log')


def authenticate():
    from google.auth.transport.requests import Request
    from google.oauth2.credentials import Credentials
    from google_auth_oauthlib.flow import InstalledAppFlow
    from googleapiclient.discovery import build

    SCOPES = ['https://www.googleapis.com/auth/youtube.upload']
    client_secrets = get_env('YOUTUBE_CLIENT_SECRETS_FILE', required=True)
    client_secrets_path = Path(client_secrets)

    if not client_secrets_path.exists():
        raise FileNotFoundError(f'Arquivo client_secrets.json não encontrado: {client_secrets_path}')

    token_path = client_secrets_path.parent / 'token.json'
    creds = None

    if token_path.exists():
        try:
            creds = Credentials.from_authorized_user_file(str(token_path), SCOPES)
        except Exception as e:
            logger.warning('Falha ao carregar token.json: %s', e)

    if not creds or not creds.valid:
        if creds and creds.expired and creds.refresh_token:
            try:
                creds.refresh(Request())
            except Exception as e:
                logger.warning('Falha ao atualizar token: %s', e)
                creds = None

        if not creds:
            flow = InstalledAppFlow.from_client_secrets_file(str(client_secrets_path), SCOPES)
            creds = flow.run_local_server(port=0)

        token_path.parent.mkdir(parents=True, exist_ok=True)
        with open(token_path, 'w', encoding='utf-8') as token:
            token.write(creds.to_json())
        logger.info('Token salvo em: %s', token_path)

    service = build('youtube', 'v3', credentials=creds)
    logger.info('Autenticação no YouTube realizada com sucesso')
    return service


def upload_video(service, video_path: str, metadata: dict) -> str:
    video_path = Path(video_path)
    if not video_path.exists():
        raise FileNotFoundError(f'Vídeo para upload não encontrado: {video_path}')

    title = metadata.get('titulo', 'Sem título')
    if '#Shorts' not in title:
        title = f'{title} #Shorts'

    description = metadata.get('descricao', '')
    tags = metadata.get('tags', [])

    body = {
        'snippet': {
            'title': title,
            'description': description,
            'tags': tags,
            'categoryId': '22',
        },
        'status': {
            'privacyStatus': 'private',
            'selfDeclaredMadeForKids': False,
            'notifySubscribers': False,
        },
    }

    logger.info('Iniciando upload do vídeo: %s', video_path.name)

    try:
        request = service.videos().insert(
            part='snippet,status',
            body=body,
            media_body=str(video_path),
        )
        response = request.execute()
        video_id = response['id']
        logger.info('Upload concluído. Video ID: %s', video_id)
        return video_id
    except Exception as e:
        logger.exception('Erro durante o upload: %s', e)
        raise


def set_thumbnail(service, video_id: str, thumbnail_path: str) -> bool:
    thumbnail_path = Path(thumbnail_path)
    if not thumbnail_path.exists():
        logger.warning('Thumbnail não encontrado: %s', thumbnail_path)
        return False

    try:
        service.thumbnails().set(
            videoId=video_id,
            media_body=str(thumbnail_path),
        ).execute()
        logger.info('Thumbnail definido para o vídeo %s', video_id)
        return True
    except Exception as e:
        logger.exception('Erro ao definir thumbnail: %s', e)
        return False
