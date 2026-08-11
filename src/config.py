import os
from pathlib import Path
from typing import Optional

from dotenv import load_dotenv

PROJECT_ROOT = Path(__file__).resolve().parent.parent

load_dotenv(PROJECT_ROOT / '.env')

INPUT_DIR = PROJECT_ROOT / 'input'
TRANSCRIPTIONS_DIR = PROJECT_ROOT / 'transcricoes'
EDITED_CLIPS_DIR = PROJECT_ROOT / 'clipes_editados'
LOGS_DIR = PROJECT_ROOT / 'logs'


def get_env(key: str, default: Optional[str] = None, required: bool = False) -> str:
    value = os.getenv(key, default)
    if required and not value:
        raise EnvironmentError(f'Variável de ambiente obrigatória não definida: {key}')
    return value if value is not None else ''


_required_vars = ['GROQ_API_KEY']

for var in _required_vars:
    _val = get_env(var, required=True)
