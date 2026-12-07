"""Coleta automática de dados de redes sociais, portais de notícias e YouTube."""

from __future__ import annotations

import json
import os
import re
import time
from pathlib import Path
from typing import Any, Dict, List, Optional
from urllib.parse import urlparse

import requests
from dotenv import load_dotenv

load_dotenv()


SOCIAL_CACHE_DIR = Path(__file__).resolve().parents[1] / "data" / "social_cache"
SOCIAL_CACHE_DIR.mkdir(parents=True, exist_ok=True)


def _cache_key(url: str) -> str:
    safe = re.sub(r"[^a-zA-Z0-9]", "_", url)
    return safe[:120]


def _load_cache(key: str) -> Optional[Dict[str, Any]]:
    path = SOCIAL_CACHE_DIR / f"{key}.json"
    if path.exists():
        with open(path, "r", encoding="utf-8") as f:
            return json.load(f)
    return None


def _save_cache(key: str, data: Dict[str, Any]) -> None:
    path = SOCIAL_CACHE_DIR / f"{key}.json"
    with open(path, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)


def fetch_telegram_public(url: str) -> Optional[Dict[str, Any]]:
    """Coleta conteúdo de canal/grupo Telegram público.

    Funciona para URLs do tipo https://t.me/nome_canal ou
    https://t.me/nome_canal/ID_POSTAGEM (público, sem login).
    """
    key = _cache_key(url)
    cached = _load_cache(key)
    if cached:
        return cached

    try:
        resp = requests.get(url, timeout=30, headers={"User-Agent": "Mozilla/5.0"})
        if resp.status_code != 200:
            return None

        title_match = re.search(r'<title>(.*?)</title>', resp.text, re.DOTALL)
        meta_desc = re.search(r'<meta\s+name="description"\s+content="(.*?)"', resp.text, re.DOTALL)
        og_desc = re.search(r'<meta\s+property="og:description"\s+content="(.*?)"', resp.text, re.DOTALL)
        preview_text = re.search(r'class="tgme_widget_message_text"[^>]*>(.*?)</div>', resp.text, re.DOTALL)

        data: Dict[str, Any] = {
            "url": url,
            "title": title_match.group(1).strip() if title_match else None,
            "description": meta_desc.group(1).strip() if meta_desc else (og_desc.group(1).strip() if og_desc else None),
            "channel_name": url.rstrip("/").split("/")[-2] if "/" in url.rstrip("/") else None,
        }

        if preview_text:
            raw = preview_text.group(1)
            raw = re.sub(r"<[^>]+>", "", raw)
            raw = raw.replace("<br>", "\n").replace("<br/>", "\n").strip()
            data["message_text"] = raw

        _save_cache(key, data)
        return data

    except Exception as e:
        return {"url": url, "error": str(e)}


def fetch_twitter_public(url: str) -> Optional[Dict[str, Any]]:
    """Coleta conteúdo de post do X/Twitter via visualização pública."""
    key = _cache_key(url)
    cached = _load_cache(key)
    if cached:
        return cached

    try:
        resp = requests.get(
            url,
            timeout=30,
            headers={
                "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36",
                "Accept": "text/html,application/xhtml+xml",
            },
        )
        if resp.status_code != 200:
            return {"url": url, "error": f"HTTP {resp.status_code}"}

        title = re.search(r'<title>(.*?)</title>', resp.text, re.DOTALL)
        meta_desc = re.search(r'<meta\s+name="description"\s+content="(.*?)"', resp.text, re.DOTALL)

        data: Dict[str, Any] = {
            "url": url,
            "title": title.group(1).strip() if title else None,
            "description": meta_desc.group(1).strip() if meta_desc else None,
        }

        _save_cache(key, data)
        return data

    except Exception as e:
        return {"url": url, "error": str(e)}


def fetch_news_article(url: str) -> Optional[Dict[str, Any]]:
    """Coleta conteúdo de artigo de notícia de portal público."""
    key = _cache_key(url)
    cached = _load_cache(key)
    if cached:
        return cached

    try:
        resp = requests.get(
            url,
            timeout=30,
            headers={"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36"},
        )
        if resp.status_code != 200:
            return {"url": url, "error": f"HTTP {resp.status_code}"}

        og_title = re.search(r'<meta\s+property="og:title"\s+content="(.*?)"', resp.text, re.DOTALL)
        og_desc = re.search(r'<meta\s+property="og:description"\s+content="(.*?)"', resp.text, re.DOTALL)
        og_site = re.search(r'<meta\s+property="og:site_name"\s+content="(.*?)"', resp.text, re.DOTALL)
        title_tag = re.search(r'<title>(.*?)</title>', resp.text, re.DOTALL)

        paragraphs = re.findall(r'<p[^>]*>(.*?)</p>', resp.text, re.DOTALL)
        clean_paragraphs = [re.sub(r"<[^>]+>", "", p).strip() for p in paragraphs]
        clean_paragraphs = [p for p in clean_paragraphs if len(p) > 40]

        data: Dict[str, Any] = {
            "url": url,
            "title": og_title.group(1).strip() if og_title else (title_tag.group(1).strip() if title_tag else None),
            "description": og_desc.group(1).strip() if og_desc else None,
            "site": og_site.group(1).strip() if og_site else None,
            "text_content": " ".join(clean_paragraphs[:20]) if clean_paragraphs else None,
            "paragraph_count": len(clean_paragraphs),
        }

        _save_cache(key, data)
        return data

    except Exception as e:
        return {"url": url, "error": str(e)}


def fetch_youtube_shorts(url: str) -> Optional[Dict[str, Any]]:
    """Coleta metadados de Short do YouTube (título, descrição).

    Para transcrição de áudio, o pipeline usa openai-whisper
    (disponível no requirements.txt) em etapa separada.
    """
    key = _cache_key(url)
    cached = _load_cache(key)
    if cached:
        return cached

    try:
        resp = requests.get(
            url,
            timeout=30,
            headers={"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36"},
        )
        if resp.status_code != 200:
            return {"url": url, "error": f"HTTP {resp.status_code}"}

        og_title = re.search(r'<meta\s+property="og:title"\s+content="(.*?)"', resp.text, re.DOTALL)
        og_desc = re.search(r'<meta\s+property="og:description"\s+content="(.*?)"', resp.text, re.DOTALL)
        title_tag = re.search(r'<title>(.*?)</title>', resp.text, re.DOTALL)
        og_image = re.search(r'<meta\s+property="og:image"\s+content="(.*?)"', resp.text, re.DOTALL)

        video_id_match = re.search(r'(?:v=|youtu\.be/|shorts/)([a-zA-Z0-9_-]{11})', url)
        video_id = video_id_match.group(1) if video_id_match else None

        data: Dict[str, Any] = {
            "url": url,
            "video_id": video_id,
            "title": og_title.group(1).strip() if og_title else (title_tag.group(1).strip() if title_tag else None),
            "description": og_desc.group(1).strip() if og_desc else None,
            "thumbnail": og_image.group(1).strip() if og_image else None,
        }

        _save_cache(key, data)
        return data

    except Exception as e:
        return {"url": url, "error": str(e)}


def collect_all_sources(urls: List[str]) -> List[Dict[str, Any]]:
    """Coleta conteúdo automaticamente de múltiplas fontes conforme o domínio."""
    results: List[Dict[str, Any]] = []

    for url in urls:
        parsed = urlparse(url)
        domain = parsed.netloc.lower()

        if "t.me" in domain or "telegram" in domain:
            data = fetch_telegram_public(url)
        elif "x.com" in domain or "twitter" in domain:
            data = fetch_twitter_public(url)
        elif "youtube" in domain or "youtu.be" in domain:
            data = fetch_youtube_shorts(url)
        elif "g1.globo" in domain or any(s in domain for s in ["noticia", "jornal", "portal"]):
            data = fetch_news_article(url)
        else:
            data = fetch_news_article(url)

        if data:
            results.append(data)

        time.sleep(1)

    return results


if __name__ == "__main__":
    urls_teste = [
        "https://g1.globo.com/rj/rio-de-janeiro/eleicoes/2026/",
        "https://g1.globo.com/politica/eleicoes/2026/",
        "https://dadosabertos.tse.jus.br/dataset/resultados-2026",
    ]
    resultados = collect_all_sources(urls_teste)
    print(json.dumps(resultados, ensure_ascii=False, indent=2))