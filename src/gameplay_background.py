from pathlib import Path
from typing import Optional
from src.config import PROJECT_ROOT
from src.utils import setup_logger

logger = setup_logger('gameplay_background', 'gameplay_background.log')


def get_default_gameplay_path() -> Path:
    return PROJECT_ROOT / 'input' / 'gameplay_background.mp4'


def validate_gameplay(path: Optional[str] = None) -> Path:
    if path:
        p = Path(path)
        if p.exists() and p.suffix.lower() in ['.mp4', '.mov', '.avi']:
            logger.info('Usando gameplay: %s', p)
            return p
    default_path = get_default_gameplay_path()
    if default_path.exists():
        logger.info('Usando gameplay padrão: %s', default_path)
        return default_path
    raise FileNotFoundError('Nenhum vídeo de gameplay encontrado. Coloque um arquivo em input/gameplay_background.mp4 ou passe --gameplay')
