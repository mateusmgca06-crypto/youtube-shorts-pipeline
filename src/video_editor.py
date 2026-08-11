import os
from pathlib import Path
from typing import Optional

from moviepy import (
    VideoFileClip,
    TextClip,
    CompositeVideoClip,
    ColorClip,
)
from src.config import EDITED_CLIPS_DIR, PROJECT_ROOT
from src.utils import setup_logger, ensure_directories

logger = setup_logger('video_editor', 'video_editor.log')



def _ensure_imagemagick():
    imagemagick_candidates = [
        PROJECT_ROOT / 'ImageMagick-7.1.2-Q16-HDRI',
        Path('C:/Program Files/ImageMagick-7.1.2-Q16-HDRI'),
    ]
    for imagemagick_dir in imagemagick_candidates:
        if imagemagick_dir.exists():
            magick_path = str(imagemagick_dir.resolve())
            if magick_path not in os.environ.get('PATH', ''):
                os.environ['PATH'] = magick_path + os.pathsep + os.environ.get('PATH', '')
                logger.info('ImageMagick adicionado ao PATH: %s', magick_path)
            return
    logger.warning('ImageMagick não encontrado em nenhum caminho conhecido')


def _get_font_path() -> Optional[str]:
    font_candidates = [
        'C:/Windows/Fonts/arial.ttf',
        'C:/Windows/Fonts/arialbd.ttf',
        '/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf',
        '/usr/share/fonts/truetype/liberation/LiberationSans-Regular.ttf',
        '/System/Library/Fonts/Helvetica.ttc',
        '/System/Library/Fonts/Arial.ttf',
    ]
    for font in font_candidates:
        if Path(font).exists():
            return font
    return None


def cut_video_segment(input_path: str, start: float, end: float, output_path: str) -> str:
    input_path = Path(input_path)
    output_path = Path(output_path)

    if not input_path.exists():
        raise FileNotFoundError(f'Vídeo de entrada não encontrado: {input_path}')

    if start >= end:
        raise ValueError(f'Intervalo de tempo inválido: start={start}, end={end}')

    logger.info('Cortando segmento: %.2f -> %.2f de %s', start, end, input_path.name)

    try:
        clip = VideoFileClip(str(input_path))
        segment = clip.subclipped(start, end)
    except Exception as e:
        logger.exception('Erro ao carregar/cortar vídeo: %s', e)
        raise

    try:
        target_width = 1080
        target_height = 1920
        target_ratio = target_width / target_height

        original_width, original_height = segment.size
        original_ratio = original_width / original_height

        if original_ratio > target_ratio:
            new_height = int(target_width / original_ratio)
            resized = segment.resized(height=target_height)
            x_center = resized.w / 2
            y_center = resized.h / 2
            cropped = resized.cropped(
                x_center=x_center,
                y_center=y_center,
                width=target_width,
                height=target_height,
            )
        else:
            new_width = int(target_height * original_ratio)
            resized = segment.resized(width=target_width)
            x_center = resized.w / 2
            y_center = resized.h / 2
            cropped = resized.cropped(
                x_center=x_center,
                y_center=y_center,
                width=target_width,
                height=target_height,
            )

        final_clip = cropped.with_fps(30)
    except Exception as e:
        logger.exception('Erro no redimensionamento/recorte: %s', e)
        clip.close()
        raise

    try:
        ensure_directories()
        final_clip.write_videofile(
            str(output_path),
            codec='libx264',
            audio_codec='aac',
            temp_audiofile=str(output_path) + '.temp-audio.m4a',
            remove_temp=True,
        )
    except Exception as e:
        logger.exception('Erro ao salvar vídeo final: %s', e)
        raise
    finally:
        clip.close()
        final_clip.close()

    logger.info('Segmento salvo em: %s', output_path)
    return str(output_path)


def add_subtitles_and_overlay(video_path: str, text: str, summary: str, output_path: str) -> str:
    video_path = Path(video_path)
    output_path = Path(output_path)

    if not video_path.exists():
        raise FileNotFoundError(f'Vídeo não encontrado: {video_path}')

    logger.info('Adicionando legendas e overlay em: %s', video_path.name)

    try:
        clip = VideoFileClip(str(video_path))
        w, h = clip.size
    except Exception as e:
        logger.exception('Erro ao carregar vídeo para overlay: %s', e)
        raise

    font_path = _get_font_path()
    font = font_path if font_path else None

    layers = [clip]

    try:
        if summary:
            summary_duration = min(5.0, clip.duration)
            summary_clip = (
                TextClip(
                    text=summary,
                    font_size=36,
                    color='white',
                    font=font,
                    size=(w - 80, None),
                    method='caption',
                    text_align='center',
                )
                .with_position(('center', 100))
                .with_duration(summary_duration)
                .with_opacity(0.9)
            )
            layers.append(summary_clip)
    except Exception as e:
        logger.warning('Falha ao criar clip de resumo: %s', e)

    try:
        if text:
            subtitle_clip = (
                TextClip(
                    text=text,
                    font_size=40,
                    color='white',
                    font=font,
                    size=(w - 80, None),
                    method='caption',
                    text_align='center',
                    stroke_color='black',
                    stroke_width=2,
                )
                .with_position(('center', h - 250))
                .with_duration(clip.duration)
                .with_opacity(0.95)
            )
            layers.append(subtitle_clip)
    except Exception as e:
        logger.warning('Falha ao criar clip de legenda: %s', e)

    try:
        final = CompositeVideoClip(layers, size=(w, h))
        ensure_directories()
        final.write_videofile(
            str(output_path),
            codec='libx264',
            audio_codec='aac',
            temp_audiofile=str(output_path) + '.temp-audio.m4a',
            remove_temp=True,
        )
    except Exception as e:
        logger.exception('Erro ao salvar vídeo com overlay: %s', e)
        raise
    finally:
        clip.close()
        if 'final' in locals():
            final.close()

    logger.info('Vídeo com overlay salvo em: %s', output_path)
    return str(output_path)


def process_highlights(video_path: str, highlights: list[dict], transcription: dict) -> list[str]:
    from datetime import datetime

    video_path = Path(video_path)
    timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
    output_files = []

    segments = transcription.get('segments', [])

    logger.info('Iniciando processamento de %d destaques', len(highlights))

    for idx, highlight in enumerate(highlights, start=1):
        start = float(highlight.get('start', 0))
        end = float(highlight.get('end', 0))
        summary = highlight.get('resumo_curto', '')
        title = highlight.get('titulo_sugerido', f'destaque_{idx}')

        slug = ''.join(c if c.isalnum() else '_' for c in title)[:40]
        base_name = f'{video_path.stem}_{timestamp}_highlight_{idx:02d}_{slug}'

        raw_output = EDITED_CLIPS_DIR / f'{base_name}_raw.mp4'
        final_output = EDITED_CLIPS_DIR / f'{base_name}_final.mp4'

        try:
            logger.info('Processando destaque %d/%d: %s', idx, len(highlights), title)
            cut_video_segment(str(video_path), start, end, str(raw_output))

            highlight_segments = [
                s['text'] for s in segments if s['start'] >= start and s['end'] <= end
            ]
            subtitle_text = ' '.join(highlight_segments).strip()

            add_subtitles_and_overlay(str(raw_output), subtitle_text, summary, str(final_output))

            output_files.append(str(final_output))
            logger.info('Destaque %d concluído: %s', idx, final_output.name)
        except Exception as e:
            logger.exception('Erro ao processar destaque %d: %s', idx, e)
            continue

    logger.info('Processamento finalizado. Clipes gerados: %d', len(output_files))
    return output_files



def create_reddit_gameplay_video(
    gameplay_path: str,
    story_text: str,
    story_title: str,
    output_path: str,
    duration: float = 60.0,
) -> str:
    _ensure_imagemagick()
    gameplay_path = Path(gameplay_path)
    output_path = Path(output_path)
    if not gameplay_path.exists():
        raise FileNotFoundError(f'Gameplay não encontrado: {gameplay_path}')

    logger.info('Criando vídeo Reddit + Gameplay: %s', story_title)

    try:
        gameplay = VideoFileClip(str(gameplay_path))
        if gameplay.duration < duration:
            gameplay = gameplay.loop(duration=duration)
        else:
            gameplay = gameplay.subclipped(0, duration)
        gameplay = gameplay.resized((1080, 1920))
        gameplay = gameplay.with_fps(30)
    except Exception as e:
        logger.exception('Erro ao carregar gameplay: %s', e)
        raise

    font_path = _get_font_path()
    font = font_path if font_path else None
    layers = [gameplay]

    try:
        if story_title:
            title_clip = (
                TextClip(
                    text=story_title,
                    font_size=72,
                    color='white',
                    font=font,
                    size=(1080 - 120, None),
                    method='caption',
                    text_align='center',
                    stroke_color='black',
                    stroke_width=6,
                )
                .with_position('center', 160)
                .with_duration(min(5.0, duration))
                .with_opacity(1.0)
            )
            title_size = title_clip.size
            title_bg = (
                ColorClip(size=(int(title_size[0]) + 40, int(title_size[1]) + 30), color=(0, 0, 0))
                .with_position('center', 140)
                .with_duration(min(5.0, duration))
                .with_opacity(0.55)
            )
            layers.extend([title_bg, title_clip])
    except Exception as e:
        logger.warning('Falha ao criar título: %s', e)

    try:
        if story_text:
            story_clip = (
                TextClip(
                    text=story_text,
                    font_size=64,
                    color='white',
                    font=font,
                    size=(1080 - 120, None),
                    method='caption',
                    text_align='center',
                    stroke_color='black',
                    stroke_width=5,
                )
                .with_position('center', 'center')
                .with_duration(duration)
                .with_opacity(1.0)
            )
            story_size = story_clip.size
            story_bg = (
                ColorClip(size=(int(story_size[0]) + 40, int(story_size[1]) + 30), color=(0, 0, 0))
                .with_position('center', 'center')
                .with_duration(duration)
                .with_opacity(0.55)
            )
            layers.extend([story_bg, story_clip])
    except Exception as e:
        logger.warning('Falha ao criar texto da história: %s', e)

    try:
        final = CompositeVideoClip(layers, size=(1080, 1920))
        ensure_directories()
        final.write_videofile(
            str(output_path),
            codec='libx264',
            audio_codec='aac',
            temp_audiofile=str(output_path) + '.temp-audio.m4a',
            remove_temp=True,
        )
    except Exception as e:
        logger.exception('Erro ao salvar vídeo final: %s', e)
        raise
    finally:
        gameplay.close()
        if 'final' in locals():
            final.close()

    logger.info('Vídeo Reddit + Gameplay salvo em: %s', output_path)
    return str(output_path)
