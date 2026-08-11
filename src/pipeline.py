import json
from datetime import datetime
from pathlib import Path
from typing import Any, Optional

from rich.progress import Progress, SpinnerColumn, TextColumn, TimeElapsedColumn

from src.config import LOGS_DIR, EDITED_CLIPS_DIR
from src.transcriber import transcribe, load_transcription
from src.llm_analyzer import analyze_transcription
from src.video_editor import process_highlights, create_reddit_gameplay_video
from src.metadata_generator import generate_metadata
from src.reddit_story import get_top_story
from src.gameplay_background import validate_gameplay
from src.youtube_uploader import authenticate, upload_video
from src.utils import setup_logger, save_json

logger = setup_logger('pipeline', 'pipeline.log')


class Pipeline:
    def __init__(self):
        logger.info('Pipeline inicializado')

    def run_full(self, video_path: str, upload: bool = False) -> dict:
        logger.info('Executando pipeline completo para: %s', video_path)

        with Progress(
            SpinnerColumn(),
            TextColumn('[progress.description]{task.description}'),
            TimeElapsedColumn(),
        ) as progress:
            task = progress.add_task('Transcrevendo vídeo...', total=None)
            transcription = transcribe(video_path)
            progress.update(task, completed=True)

            task = progress.add_task('Analisando destaques...', total=None)
            analysis = analyze_transcription(transcription)
            highlights = analysis.get('highlights', [])
            progress.update(task, completed=True)

            task = progress.add_task('Editando vídeos...', total=None)
            clip_paths = process_highlights(video_path, highlights, transcription)
            progress.update(task, completed=True)

            task = progress.add_task('Gerando metadados...', total=None)
            metadata_list = []
            for highlight in highlights:
                context = ' '.join(s['text'] for s in transcription.get('segments', [])[:20])
                metadata = generate_metadata(highlight, context)
                metadata_list.append(metadata)
            progress.update(task, completed=True)

            upload_results = []
            if upload and clip_paths:
                task = progress.add_task('Fazendo upload para o YouTube...', total=None)
                service = authenticate()
                for clip_path, meta in zip(clip_paths, metadata_list):
                    try:
                        video_id = upload_video(service, clip_path, meta)
                        upload_results.append({'clip': clip_path, 'video_id': video_id})
                    except Exception as e:
                        logger.exception('Falha no upload do clipe %s: %s', clip_path, e)
                        upload_results.append({'clip': clip_path, 'error': str(e)})
                progress.update(task, completed=True)

        results = {
            'video_path': video_path,
            'transcription_language': transcription.get('language'),
            'highlights_count': len(highlights),
            'clips_generated': len(clip_paths),
            'metadata': metadata_list,
            'upload_results': upload_results,
            'timestamp': datetime.now().isoformat(),
        }

        summary_path = self._save_summary(results)
        logger.info('Pipeline concluído. Resumo salvo em: %s', summary_path)
        return results

    def run_step(self, step: str, video_path: str, **kwargs: Any) -> Any:
        logger.info('Executando passo individual: %s', step)

        if step == 'transcribe':
            model = kwargs.get('model', 'base')
            return transcribe(video_path, model=model)

        elif step == 'analyze':
            transcription = load_transcription(video_path)
            return analyze_transcription(transcription)

        elif step == 'edit':
            transcription = load_transcription(video_path)
            highlights = kwargs.get('highlights', [])
            return process_highlights(video_path, highlights, transcription)

        elif step == 'metadata':
            highlight = kwargs.get('highlight', {})
            context = kwargs.get('context', '')
            return generate_metadata(highlight, context)

        elif step == 'upload':
            service = authenticate()
            video_file = kwargs.get('video_path')
            metadata = kwargs.get('metadata', {})
            return upload_video(service, video_file, metadata)

        else:
            raise ValueError(f'Passo desconhecido: {step}')



    def run_reddit_gameplay(self, subreddit: str = 'AskReddit', gameplay_path: Optional[str] = None, upload: bool = False) -> dict:
        logger.info('Executando modo Reddit + Gameplay')

        story = get_top_story(subreddit)
        if not story:
            raise RuntimeError('Nenhuma história encontrada no Reddit')

        gameplay = validate_gameplay(gameplay_path)
        story_text = story.get('text', '') or story.get('title', '')
        story_title = story.get('title', 'História do Reddit')
        timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
        output_path = EDITED_CLIPS_DIR / f'reddit_{timestamp}_{subreddit}_final.mp4'

        with Progress(
            SpinnerColumn(),
            TextColumn('[progress.description]{task.description}'),
            TimeElapsedColumn(),
        ) as progress:
            task = progress.add_task('Gerando vídeo Reddit + Gameplay...', total=None)
            create_reddit_gameplay_video(
                gameplay_path=str(gameplay),
                story_text=story_text[:500],
                story_title=story_title[:100],
                output_path=str(output_path),
                duration=min(60.0, max(30.0, len(story_text) * 0.15)),
            )
            progress.update(task, completed=True)

        metadata = {'titulo': f'História do Reddit: {story_title}','descricao': story_text[:500],'tags': ['reddit', 'shorts', 'storytime', 'gameplay']}

        upload_results = []
        if upload:
            task = progress.add_task('Fazendo upload...', total=None)
            service = authenticate()
            try:
                video_id = upload_video(service, str(output_path), metadata)
                upload_results.append({'clip': str(output_path), 'video_id': video_id})
            except Exception as e:
                logger.exception('Falha no upload: %s', e)
                upload_results.append({'clip': str(output_path), 'error': str(e)})

        results = {'mode': 'reddit_gameplay','story': story,'video_path': str(output_path),'upload_results': upload_results,'timestamp': datetime.now().isoformat()}
        self._save_summary(results)
        return results

    def _save_summary(self, results: dict) -> str:
        timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
        summary_path = LOGS_DIR / f'pipeline_summary_{timestamp}.json'
        save_json(results, summary_path)
        return str(summary_path)
