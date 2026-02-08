import requests
from bs4 import BeautifulSoup
import time
import re
from urllib.parse import urljoin
from concurrent.futures import ThreadPoolExecutor, as_completed
import threading

class CNVSWebScraper:
    # Regex compilados (muito mais rápido)
    REGEX_PATTERN_1 = re.compile(r'https?://server[^"\s]*?\.mp4[^"\s]*', re.IGNORECASE)
    REGEX_PATTERN_2 = re.compile(r'https?://[^"\s]*playmycnvs[^"\s]*?\.mp4[^"\s]*', re.IGNORECASE)
    
    def __init__(self, token):
        self.base_url = "https://cnvsweb.stream"
        self.token = token
        self.session = requests.Session()
        self.session.headers.update({
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36',
            'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8',
            'Accept-Language': 'pt-BR,pt;q=0.9',
            'Referer': 'https://cnvsweb.stream/',
        })
        self.logged_in = False
        self._lock = threading.Lock()
    
    def login(self):
        """Login ultra rápido"""
        try:
            payload = {
                'uid': None, 'email': None, 'token': self.token,
                'emailVerified': None, 'displayName': None,
                'photoURL': None, 'phoneNumber': None, 'referer': ''
            }
            
            headers = {
                'Content-Type': 'application/x-www-form-urlencoded; charset=UTF-8',
                'X-Requested-With': 'XMLHttpRequest',
                'Origin': self.base_url
            }
            
            response = self.session.post(
                f"{self.base_url}/ajax/login.php",
                data=payload,
                headers=headers,
                timeout=5
            )
            
            if response.status_code == 200:
                data = response.json()
                if data.get('status') == 'success':
                    redirect = data.get('redirect', self.base_url)
                    r = self.session.get(redirect, timeout=5)
                    if r.status_code == 200 and '/login' not in r.url:
                        self.logged_in = True
                        return True
            return False
        except:
            return False
    
    def get_most_watched_today(self, get_video_urls=True, max_episodes_per_series=3):
        """Mais assistidos com processamento PARALELO"""
        try:
            response = self.session.get(self.base_url, timeout=5)
            soup = BeautifulSoup(response.content, 'lxml')
            
            # Encontra seção
            section = None
            for h5 in soup.find_all('h5'):
                if 'Mais Visto' in h5.text:
                    section = h5
                    break
            
            if not section:
                return {'movies': [], 'series': [], 'summary': {'total': 0, 'movies': 0, 'series': 0}}
            
            container = section.find_parent('div', class_='col-12')
            if not container:
                return {'movies': [], 'series': [], 'summary': {'total': 0, 'movies': 0, 'series': 0}}
            
            items = container.find_all('div', class_='swiper-slide')
            if not items:
                items = container.find_all('div', class_='item')
            
            print(f"📊 {len(items)} itens")
            
            # PROCESSAMENTO PARALELO
            movies_list = []
            series_list = []
            
            def process_item(item):
                """Processa um item em paralelo"""
                try:
                    info = item.find('div', class_='info')
                    if not info:
                        return None
                    
                    title = info.find('h6')
                    title = title.text.strip() if title else ""
                    
                    link = info.find('a', href=True)
                    watch_link = link['href'] if link else ""
                    
                    tags = info.find('p', class_='tags')
                    duration = year = imdb = ""
                    
                    if tags:
                        spans = tags.find_all('span')
                        if len(spans) >= 1: duration = spans[0].text.strip()
                        if len(spans) >= 2: year = spans[1].text.strip()
                        if len(spans) >= 3: imdb = spans[2].text.strip()
                    
                    is_series = 'temp' in duration.lower() or '/watch/' in watch_link
                    
                    data = {
                        'title': title,
                        'type': 'series' if is_series else 'movie',
                        'duration_or_seasons': duration,
                        'year': year,
                        'imdb': imdb,
                        'watch_link': urljoin(self.base_url, watch_link)
                    }
                    
                    if is_series:
                        if get_video_urls and max_episodes_per_series > 0:
                            data['episodes'] = self._extract_series_episodes_fast(
                                data['watch_link'],
                                max_episodes_per_series
                            )
                        else:
                            data['episodes'] = []
                        return ('series', data)
                    else:
                        if get_video_urls:
                            player, video = self._extract_movie_video_fast(watch_link)
                            data['player_url'] = player
                            data['video_url'] = video
                        return ('movie', data)
                except:
                    return None
            
            # Processa em paralelo com até 8 threads
            with ThreadPoolExecutor(max_workers=8) as executor:
                futures = [executor.submit(process_item, item) for item in items]
                
                for future in as_completed(futures):
                    result = future.result()
                    if result:
                        tipo, data = result
                        if tipo == 'movie':
                            movies_list.append(data)
                        else:
                            series_list.append(data)
            
            return {
                'movies': movies_list,
                'series': series_list,
                'summary': {
                    'total': len(movies_list) + len(series_list),
                    'movies': len(movies_list),
                    'series': len(series_list)
                }
            }
        except Exception as e:
            print(f"✗ Erro: {e}")
            return {'movies': [], 'series': [], 'summary': {'total': 0, 'movies': 0, 'series': 0}}
    
    def search_movies(self, query, get_video_urls=True, max_episodes_per_series=3):
        """Busca com processamento PARALELO"""
        try:
            response = self.session.get(
                f"{self.base_url}/search",
                params={'q': query},
                timeout=5
            )
            soup = BeautifulSoup(response.content, 'lxml')
            
            items = soup.find_all('div', class_='item')
            print(f"🔍 {len(items)} resultados")
            
            movies_list = []
            series_list = []
            
            def process_item(item):
                try:
                    info = item.find('div', class_='info')
                    if not info:
                        return None
                    
                    title = info.find('h6')
                    title = title.text.strip() if title else ""
                    
                    link = info.find('a', href=True)
                    watch_link = link['href'] if link else ""
                    
                    tags = info.find('p', class_='tags')
                    duration = year = imdb = ""
                    
                    if tags:
                        spans = tags.find_all('span')
                        if len(spans) >= 1: duration = spans[0].text.strip()
                        if len(spans) >= 2: year = spans[1].text.strip()
                        if len(spans) >= 3: imdb = spans[2].text.strip()
                    
                    is_series = 'temp' in duration.lower() or '/watch/' in watch_link
                    
                    data = {
                        'title': title,
                        'type': 'series' if is_series else 'movie',
                        'duration_or_seasons': duration,
                        'year': year,
                        'imdb': imdb,
                        'watch_link': urljoin(self.base_url, watch_link)
                    }
                    
                    if is_series:
                        if get_video_urls and max_episodes_per_series > 0:
                            data['episodes'] = self._extract_series_episodes_fast(
                                data['watch_link'],
                                max_episodes_per_series
                            )
                        else:
                            data['episodes'] = []
                        return ('series', data)
                    else:
                        if get_video_urls:
                            player, video = self._extract_movie_video_fast(watch_link)
                            data['player_url'] = player
                            data['video_url'] = video
                        return ('movie', data)
                except:
                    return None
            
            # Paralelo
            with ThreadPoolExecutor(max_workers=8) as executor:
                futures = [executor.submit(process_item, item) for item in items]
                
                for future in as_completed(futures):
                    result = future.result()
                    if result:
                        tipo, data = result
                        if tipo == 'movie':
                            movies_list.append(data)
                        else:
                            series_list.append(data)
            
            return {
                'movies': movies_list,
                'series': series_list,
                'summary': {
                    'total': len(movies_list) + len(series_list),
                    'movies': len(movies_list),
                    'series': len(series_list)
                }
            }
        except Exception as e:
            print(f"✗ Erro: {e}")
            return {'movies': [], 'series': [], 'summary': {'total': 0, 'movies': 0, 'series': 0}}
    
    def _extract_movie_video_fast(self, watch_link):
        """Extrai vídeo de filme ULTRA RÁPIDO"""
        try:
            url = urljoin(self.base_url, watch_link)
            r = self.session.get(url, timeout=5)
            soup = BeautifulSoup(r.content, 'lxml')
            
            # Botão ASSISTIR
            player_url = None
            for btn in soup.find_all('a', class_='btn'):
                if 'ASSISTIR' in btn.text.upper() and btn.get('href'):
                    if 'playcnvs.stream' in btn['href']:
                        player_url = btn['href']
                        break
            
            if not player_url:
                return None, None
            
            # Extrai vídeo
            video = self._extract_video_fast(player_url)
            return player_url, video
        except:
            return None, None
    
    def _extract_series_episodes_fast(self, series_url, max_episodes):
        """Extrai episódios ULTRA RÁPIDO com paralelo"""
        try:
            r = self.session.get(series_url, timeout=5)
            soup = BeautifulSoup(r.content, 'lxml')
            
            season_select = soup.find('select', {'id': 'seasonSelect'})
            if not season_select:
                return []
            
            first_season = season_select.find('option')
            if not first_season:
                return []
            
            season_value = first_season.get('value', '')
            episode_divs = soup.find_all('div', {'data-season': season_value})[:max_episodes]
            
            episodes = []
            
            def process_episode(ep_div):
                try:
                    link = ep_div.find('a', href=True)
                    if not link:
                        return None
                    
                    title = ep_div.find('h6')
                    title = title.text.strip() if title else ""
                    
                    player_url = link['href']
                    video = self._extract_video_fast(player_url)
                    
                    return {
                        'title': title,
                        'player_url': player_url,
                        'video_url': video
                    }
                except:
                    return None
            
            # Paralelo
            with ThreadPoolExecutor(max_workers=4) as executor:
                futures = [executor.submit(process_episode, div) for div in episode_divs]
                for future in as_completed(futures):
                    result = future.result()
                    if result:
                        episodes.append(result)
            
            return episodes
        except:
            return []
    
    def _extract_video_fast(self, player_url):
        """Extrai URL de vídeo ULTRA RÁPIDO com regex compilado"""
        try:
            r = self.session.get(player_url, timeout=5)
            html = r.text
            
            # Regex compilado - MUITO mais rápido
            match = self.REGEX_PATTERN_1.search(html)
            if match:
                return match.group(0).strip('"\'\\')
            
            match = self.REGEX_PATTERN_2.search(html)
            if match:
                return match.group(0).strip('"\'\\')
            
            return None
        except:
            return None


def main():
    """Teste"""
    TOKEN = "LTN8DREM"
    
    print("="*60)
    print("CNVSWeb Scraper - VERSÃO ULTRA")
    print("="*60)
    
    scraper = CNVSWebScraper(TOKEN)
    
    if not scraper.login():
        print("\n✗ Falha no login")
        return
    
    print("\n🧪 Teste: Most Watched")
    start = time.time()
    result = scraper.get_most_watched_today(get_video_urls=True, max_episodes_per_series=3)
    elapsed = time.time() - start
    
    print(f"\n✓ {elapsed:.2f}s")
    print(f"📊 {result['summary']['total']} itens")
    print(f"   🎬 {result['summary']['movies']} filmes")
    print(f"   📺 {result['summary']['series']} séries")
    
    if result['movies']:
        m = result['movies'][0]
        print(f"\n🎬 {m['title']}")
        if m.get('video_url'):
            print(f"   ✓ Vídeo OK")

if __name__ == "__main__":
    main()
