import re
from urllib.parse import quote

import requests

DOI_REGEX = re.compile(r"(10\.\d{4,9}/[-._;()/:A-Z0-9]+)", re.IGNORECASE)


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


def doi_exists_crossref(doi: str, timeout: int = 15) -> tuple[bool, str]:
    """
    Validate DOI existence on Crossref.
    Returns (True/False, message).
    - 200: exists
    - 404: not found
    - others: network/server/limit error
    """
    doi = clean_doi(doi)
    if not doi:
        return False, "DOI vazio"

    encoded_doi = quote(doi, safe="")
    url = f"https://api.crossref.org/works/{encoded_doi}"

    try:
        r = requests.get(url, timeout=timeout, headers={"User-Agent": "doi-audit/1.0"})
    except requests.RequestException as e:
        return False, f"Falha de rede/timeout: {e}"

    if r.status_code == 200:
        return True, "OK"
    if r.status_code == 404:
        return False, "Nao encontrado (404)"
    if r.status_code == 429:
        return False, "Limite de requisicoes (429)"
    return False, f"HTTP {r.status_code}"
