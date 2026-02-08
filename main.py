from flask import Flask, jsonify, request
from cnvsweb_scraper import CNVSWebScraper
import threading
import os

app = Flask(__name__)

# Token de acesso
TOKEN = os.environ.get('TOKEN', 'LTN8DREM')

# Scraper global
scraper = None
scraper_lock = threading.Lock()

def get_scraper():
    """Obtém o scraper (lazy initialization)"""
    global scraper
    
    if scraper and scraper.logged_in:
        return scraper
    
    with scraper_lock:
        if scraper and scraper.logged_in:
            return scraper
        
        try:
            print("🚀 Inicializando scraper...")
            new_scraper = CNVSWebScraper(TOKEN)
            
            # Tenta login 2 vezes
            for attempt in range(2):
                if new_scraper.login():
                    scraper = new_scraper
                    print(f"✓ Scraper OK")
                    return scraper
                print(f"⚠ Retry {attempt + 1}/2")
            
            return None
        except Exception as e:
            print(f"✗ Erro: {e}")
            return None

@app.route('/')
def home():
    """Página inicial"""
    return jsonify({
        'status': 'online',
        'version': '5.0.0 ULTRA',
        'optimizations': [
            'Processamento paralelo com ThreadPoolExecutor',
            'Regex compilado e cache local',
            'Parser lxml ultra rápido',
            'SEM CACHE - sempre dados frescos',
            'Timeout agressivos (5s)',
            'Max 3 episódios por série padrão'
        ],
        'endpoints': {
            '/api/most-watched': 'Mais assistidos (3-6s)',
            '/api/search?q=query': 'Busca com vídeos (2-4s)',
            '/api/search-fast?q=query': 'Busca sem vídeos (<1s)'
        }
    })

@app.route('/health')
def health():
    """Health check"""
    s = scraper
    return jsonify({
        'status': 'healthy' if (s and s.logged_in) else 'ready',
        'scraper_ready': bool(s and s.logged_in)
    })

@app.route('/api/most-watched')
def most_watched():
    """Mais assistidos - SEM CACHE"""
    s = get_scraper()
    if not s:
        return jsonify({'success': False, 'error': 'Scraper indisponível'}), 503
    
    try:
        limit = request.args.get('limit', type=int)
        max_episodes = request.args.get('max_episodes', default=3, type=int)
        
        result = s.get_most_watched_today(
            get_video_urls=True,
            max_episodes_per_series=max_episodes
        )
        
        movies = result['movies']
        series = result['series']
        
        if limit and limit > 0:
            movies = movies[:limit]
            series = series[:limit]
        
        return jsonify({
            'success': True,
            'summary': {
                'total': len(movies) + len(series),
                'movies': len(movies),
                'series': len(series)
            },
            'movies': movies,
            'series': series
        })
    except Exception as e:
        print(f"Erro: {e}")
        return jsonify({'success': False, 'error': str(e)}), 500

@app.route('/api/search')
def search():
    """Busca com vídeos - SEM CACHE"""
    query = request.args.get('q', '')
    if not query:
        return jsonify({'success': False, 'error': 'Parâmetro "q" obrigatório'}), 400
    
    s = get_scraper()
    if not s:
        return jsonify({'success': False, 'error': 'Scraper indisponível'}), 503
    
    try:
        limit = request.args.get('limit', type=int)
        max_episodes = request.args.get('max_episodes', default=3, type=int)
        
        result = s.search_movies(
            query,
            get_video_urls=True,
            max_episodes_per_series=max_episodes
        )
        
        movies = result['movies']
        series = result['series']
        
        if limit and limit > 0:
            movies = movies[:limit]
            series = series[:limit]
        
        return jsonify({
            'success': True,
            'query': query,
            'summary': {
                'total': len(movies) + len(series),
                'movies': len(movies),
                'series': len(series)
            },
            'movies': movies,
            'series': series
        })
    except Exception as e:
        print(f"Erro: {e}")
        return jsonify({'success': False, 'error': str(e)}), 500

@app.route('/api/search-fast')
def search_fast():
    """Busca rápida sem vídeos - SEM CACHE"""
    query = request.args.get('q', '')
    if not query:
        return jsonify({'success': False, 'error': 'Parâmetro "q" obrigatório'}), 400
    
    s = get_scraper()
    if not s:
        return jsonify({'success': False, 'error': 'Scraper indisponível'}), 503
    
    try:
        limit = request.args.get('limit', type=int)
        
        result = s.search_movies(query, get_video_urls=False, max_episodes_per_series=0)
        
        movies = result['movies']
        series = result['series']
        
        if limit and limit > 0:
            movies = movies[:limit]
            series = series[:limit]
        
        return jsonify({
            'success': True,
            'query': query,
            'summary': {
                'total': len(movies) + len(series),
                'movies': len(movies),
                'series': len(series)
            },
            'movies': movies,
            'series': series
        })
    except Exception as e:
        print(f"Erro: {e}")
        return jsonify({'success': False, 'error': str(e)}), 500

@app.errorhandler(404)
def not_found(e):
    return jsonify({
        'success': False,
        'error': 'Endpoint não encontrado',
        'available': ['/', '/health', '/api/most-watched', '/api/search', '/api/search-fast']
    }), 404

if __name__ == '__main__':
    port = int(os.environ.get('PORT', 8080))
    app.run(host='0.0.0.0', port=port, debug=False)
