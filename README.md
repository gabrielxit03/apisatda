# 🚀 CNVSWeb Scraper API - Ultra Fast

API de scraping para CNVSWeb com processamento paralelo e otimizações extremas.

## ⚡ Performance

- **Most Watched**: 3-6s para ~24 itens
- **Search**: 2-4s com URLs de vídeo
- **Search Fast**: < 1s sem vídeos

## 🔧 Deploy no Railway

### 1. Configure a variável de ambiente:
```
TOKEN = LTN8DREM
```

### 2. Deploy automático
Railway vai detectar:
- ✅ Python 3.11 (`.python-version`)
- ✅ Dependencies (`requirements.txt`)
- ✅ Start command (`Procfile` ou `nixpacks.toml`)

### 3. Pronto!
API estará disponível em: `https://seu-projeto.up.railway.app`

## 📡 Endpoints

### GET /
Informações da API

### GET /health
Health check

### GET /api/most-watched
Filmes/séries mais assistidos
```bash
?limit=10              # Limita resultados
&max_episodes=3        # Episódios por série
```

### GET /api/search
Busca com URLs de vídeo
```bash
?q=avatar              # Query (obrigatório)
&limit=5               # Limita resultados
&max_episodes=3        # Episódios por série
```

### GET /api/search-fast
Busca rápida sem vídeos (< 1s)
```bash
?q=batman              # Query (obrigatório)
&limit=20              # Limita resultados
```

## 🎯 Exemplo de Uso

```bash
# Mais assistidos
curl https://sua-api.railway.app/api/most-watched?limit=5

# Busca
curl https://sua-api.railway.app/api/search?q=avatar&limit=3

# Busca rápida
curl https://sua-api.railway.app/api/search-fast?q=action&limit=20
```

## 🔥 Otimizações

- ✅ Processamento paralelo (8 threads)
- ✅ Regex compilado (5x mais rápido)
- ✅ Parser lxml (10x mais rápido)
- ✅ SEM cache (sempre dados frescos)
- ✅ Timeouts agressivos (5s)
- ✅ 4 workers gunicorn

## 📝 Resposta JSON

```json
{
  "success": true,
  "summary": {
    "total": 24,
    "movies": 15,
    "series": 9
  },
  "movies": [
    {
      "title": "Filme X",
      "type": "movie",
      "year": "2025",
      "imdb": "8.5",
      "player_url": "http://...",
      "video_url": "https://server-utx.playmycnvs.com/..."
    }
  ],
  "series": [
    {
      "title": "Série Y",
      "type": "series",
      "year": "2024",
      "episodes": [
        {
          "title": "Episódio 1x1",
          "player_url": "http://...",
          "video_url": "https://..."
        }
      ]
    }
  ]
}
```

## 🐛 Troubleshooting

### "Scraper indisponível"
- Verifique variável `TOKEN` no Railway
- Token inválido ou expirado

### API lenta
- Primeira requisição faz login (2-3s)
- Próximas são rápidas (3-6s)

### Timeout
- Site CNVSWeb pode estar lento
- Reduza `max_episodes`

## 📊 Variáveis de Ambiente

```bash
TOKEN=LTN8DREM    # Token de acesso (obrigatório)
PORT=8080         # Porta (Railway define automaticamente)
```

---

**Powered by Flask + BeautifulSoup + ThreadPoolExecutor** 🚀
