import requests
from typing import Optional, Dict, Any
from src.utils import setup_logger

logger = setup_logger('reddit_story', 'reddit_story.log')


def fetch_story(subreddit: str = 'AskReddit', sort: str = 'top', limit: int = 10) -> list[dict]:
    url = f'https://old.reddit.com/r/{subreddit}/{sort}.json?limit={limit}'
    headers = {'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36'}
    logger.info('Buscando histórias do r/%s (%s)', subreddit, sort)
    try:
        r = requests.get(url, headers=headers, timeout=20)
        r.raise_for_status()
        data = r.json()
    except Exception as e:
        logger.warning('Reddit bloqueado, usando histórias de exemplo: %s', e)
        return [
            {
                'title': 'What is the most unexplained event you have experienced?',
                'text': 'One time I was walking home at night and saw a figure that seemed to follow me everywhere. Every time I turned around, it was there. When I finally ran, I could hear footsteps matching mine. I never found out what it was.',
                'score': 15000,
                'author': 'reddit_user',
                'url': 'https://reddit.com/r/AskReddit',
                'num_comments': 800,
            },
        ]

    stories = []
    for child in data.get('data', {}).get('children', []):
        post = child.get('data', {})
        stories.append({
            'title': post.get('title', ''),
            'text': post.get('selftext', '') or post.get('title', ''),
            'score': post.get('score', 0),
            'author': post.get('author', 'unknown'),
            'url': f'https://reddit.com{post.get('permalink', '')}',
            'num_comments': post.get('num_comments', 0),
        })
    logger.info('%d histórias coletadas', len(stories))
    return stories


def get_top_story(subreddit: str = 'AskReddit') -> Optional[Dict[str, Any]]:
    stories = fetch_story(subreddit, sort='top', limit=5)
    if not stories:
        return None
    best = max(stories, key=lambda x: x.get('score', 0))
    logger.info('História escolhida: %s', best.get('title'))
    return best
