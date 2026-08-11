import argparse
import sys
from pathlib import Path

sys.stdout.reconfigure(encoding='utf-8')

from rich.console import Console
from rich.panel import Panel
from rich.text import Text

from src.pipeline import Pipeline
from src.utils import setup_logger

console = Console(color_system='standard')
logger = setup_logger('main', 'main.log')


def main():
    parser = argparse.ArgumentParser(description='Pipeline de geração de YouTube Shorts a partir de podcasts')
    parser.add_argument('input_video_path', help='Caminho do vídeo de entrada')
    parser.add_argument(
        '--step',
        choices=['transcribe', 'analyze', 'edit', 'metadata', 'upload', 'full', 'reddit-gameplay'],
        default='full',
        help='Passo do pipeline para executar',
    )
    parser.add_argument('--upload', action='store_true', help='Habilitar upload para o YouTube')
    parser.add_argument('--gameplay', help='Caminho do vídeo de gameplay de fundo')
    parser.add_argument('--subreddit', default='AskReddit', help='Subreddit para buscar histórias')
    parser.add_argument('--dry-run', action='store_true', help='Executar sem efeitos colaterais')
    parser.add_argument('--model', default='base', help='Modelo Whisper (base, small, medium, large)')
    parser.add_argument('--max-highlights', type=int, default=8, help='Número máximo de destaques')

    args = parser.parse_args()

    input_path = Path(args.input_video_path)
    if not input_path.exists():
        console.print(f'[bold red]Erro:[/bold red] Arquivo não encontrado: {input_path}')
        sys.exit(1)

    console.print(
        Panel.fit(
            Text(f'Pipeline YouTube Shorts\nEntrada: {input_path.name}', style='bold blue'),
            title='Iniciando',
        )
    )

    pipeline = Pipeline()

    try:
        if args.dry_run:
            console.print('[yellow]Modo dry-run ativado. Nenhum upload ou escrita será realizado.[/yellow]')

        if args.step == 'reddit-gameplay':
            results = pipeline.run_reddit_gameplay(subreddit=args.subreddit, gameplay_path=args.gameplay, upload=args.upload)
            console.print(f'[green]Vídeo Reddit + Gameplay criado![/green]')
            console.print(f'Story: {results.get("story", {}).get('title', 'N/A')}')
        elif args.step == 'full':
            results = pipeline.run_full(str(input_path), upload=args.upload)
            console.print(f'[green]Pipeline concluído![/green]')
            console.print(f'Destaques encontrados: {results.get("highlights_count", 0)}')
            console.print(f'Clipes gerados: {results.get("clips_generated", 0)}')
        else:
            result = pipeline.run_step(args.step, str(input_path), model=args.model, max_highlights=args.max_highlights)
            console.print(f'[green]Passo "{args.step}" concluído.[/green]')

    except Exception as e:
        console.print(f'[bold red]Erro no pipeline:[/bold red] {e}')
        logger.exception('Erro não tratado no main')
        sys.exit(1)

if __name__ == '__main__':
    main()
