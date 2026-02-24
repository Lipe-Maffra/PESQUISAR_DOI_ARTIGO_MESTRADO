import re
import unicodedata
from urllib.parse import quote

import requests

DOI_REGEX = re.compile(r"(10\.\d{4,9}/[-._;()/:A-Z0-9]+)", re.IGNORECASE)
STOPWORDS = {
    "the",
    "and",
    "for",
    "with",
    "from",
    "that",
    "this",
    "into",
    "using",
    "study",
    "analysis",
    "de",
    "da",
    "do",
    "dos",
    "das",
    "para",
    "com",
    "uma",
    "por",
    "em",
}


def clean_doi(raw: str) -> str:
    """
    Remove common punctuation glued to DOI (end of sentence)
    and extra spaces.
    """
    if not raw:
        return ""
    return raw.strip().rstrip(").,;:]}>\"'")


def extract_dois(text: str) -> list[str]:
    """
    Extract DOIs from text using regex and remove duplicates preserving order.
    """
    if not text:
        return []

    matches = DOI_REGEX.findall(text)
    cleaned = [clean_doi(m) for m in matches]

    seen = set()
    unique: list[str] = []
    for d in cleaned:
        key = d.lower()
        if key not in seen:
            seen.add(key)
            unique.append(d)

    return unique


def extract_doi_mentions(text: str, context_chars: int = 220) -> list[tuple[str, str]]:
    """
    Return unique DOI mentions with surrounding context.
    Output: [(doi, context_nearby), ...]
    """
    if not text:
        return []

    mentions: list[tuple[str, str]] = []
    seen = set()
    for m in DOI_REGEX.finditer(text):
        doi = clean_doi(m.group(1))
        key = doi.lower()
        if not doi or key in seen:
            continue
        seen.add(key)
        start = max(0, m.start() - context_chars)
        end = min(len(text), m.end() + context_chars)
        context = " ".join(text[start:end].split())
        mentions.append((doi, context))
    return mentions


def _normalize(text: str) -> str:
    text = unicodedata.normalize("NFKD", text)
    text = "".join(ch for ch in text if not unicodedata.combining(ch))
    text = text.lower()
    text = re.sub(r"[^a-z0-9\s]", " ", text)
    return re.sub(r"\s+", " ", text).strip()


def _extract_year(message: dict) -> str:
    for key in ("published-print", "published-online", "issued", "created"):
        part = message.get(key) or {}
        date_parts = part.get("date-parts") or []
        if date_parts and date_parts[0]:
            year = date_parts[0][0]
            if isinstance(year, int):
                return str(year)
    return ""


def doi_exists_crossref(doi: str, timeout: int = 15) -> tuple[bool, str, dict | None]:
    """
    Validate DOI existence on Crossref.
    Returns (True/False, message, metadata).
    metadata keys: title, year, authors
    - 200: exists
    - 404: not found
    - others: network/server/limit error
    """
    doi = clean_doi(doi)
    if not doi:
        return False, "DOI vazio", None

    encoded_doi = quote(doi, safe="")
    url = f"https://api.crossref.org/works/{encoded_doi}"

    try:
        r = requests.get(url, timeout=timeout, headers={"User-Agent": "doi-audit/1.0"})
    except requests.RequestException as e:
        return False, f"Falha de rede/timeout: {e}", None

    if r.status_code == 200:
        message = (r.json() or {}).get("message") or {}
        titles = message.get("title") or []
        title = titles[0] if titles else ""
        authors = []
        for author in message.get("author", []):
            family = (author.get("family") or "").strip()
            if family:
                authors.append(family)
        metadata = {
            "title": title,
            "year": _extract_year(message),
            "authors": authors,
        }
        return True, "OK", metadata
    if r.status_code == 404:
        return False, "Nao encontrado (404)", None
    if r.status_code == 429:
        return False, "Limite de requisicoes (429)", None
    return False, f"HTTP {r.status_code}", None


def reference_context_matches(doi: str, context: str, metadata: dict | None) -> tuple[str, str]:
    """
    Heuristic check if local reference context appears compatible with DOI metadata.
    Returns (status, detail):
    - MATCH
    - SUSPICIOUS_MISMATCH
    - INCONCLUSIVE
    """
    if not metadata:
        return "INCONCLUSIVE", "Sem metadados para comparar"

    context_n = _normalize(context)
    if not context_n:
        return "INCONCLUSIVE", "Sem contexto textual perto do DOI"

    title = _normalize(metadata.get("title", ""))
    year = (metadata.get("year") or "").strip()
    authors = [_normalize(a) for a in metadata.get("authors", []) if a]

    title_tokens = []
    for token in title.split():
        if len(token) >= 5 and token not in STOPWORDS:
            title_tokens.append(token)

    title_tokens = list(dict.fromkeys(title_tokens))
    title_hits = sum(1 for t in title_tokens[:10] if t in context_n)
    year_hit = bool(year and year in context_n)
    author_hit = any(a and a in context_n for a in authors[:6])

    if title_hits >= 2 and (year_hit or author_hit):
        return "MATCH", f"Contexto compativel (titulo={title_hits}, ano={year_hit}, autor={author_hit})"
    if title_hits >= 3:
        return "MATCH", f"Contexto compativel por titulo (hits={title_hits})"
    if title_hits == 0 and not year_hit and not author_hit:
        return "SUSPICIOUS_MISMATCH", "DOI existe, mas contexto nao bate com titulo/ano/autores"

    return "INCONCLUSIVE", f"Comparacao inconclusiva (titulo={title_hits}, ano={year_hit}, autor={author_hit})"
