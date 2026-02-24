import csv
import sys
from pathlib import Path
from urllib.parse import quote

from docx import Document
from pypdf import PdfReader

from doi_utils import doi_exists_crossref, extract_doi_mentions, reference_context_matches


def build_doi_url(doi: str) -> str:
    return f"https://doi.org/{quote(doi, safe='/')}"


def extract_text_from_docx(file_path: Path) -> str:
    doc = Document(str(file_path))
    parts = [p.text for p in doc.paragraphs]

    # Also collect text from tables.
    for table in doc.tables:
        for row in table.rows:
            for cell in row.cells:
                parts.append(cell.text)

    return "\n".join(parts)


def extract_text_from_pdf(file_path: Path) -> str:
    reader = PdfReader(str(file_path))
    parts = []
    for page in reader.pages:
        txt = page.extract_text() or ""
        parts.append(txt)
    return "\n".join(parts)


def extract_text_from_txt(file_path: Path) -> str:
    return file_path.read_text(encoding="utf-8", errors="ignore")


def write_txt_report(
    out_path: Path,
    file_name: str,
    matched: list[tuple[str, str]],
    suspicious: list[tuple[str, str]],
    inconclusive: list[tuple[str, str]],
    invalid: list[tuple[str, str]],
) -> None:
    with out_path.open("w", encoding="utf-8") as f:
        f.write(f"Arquivo: {file_name}\n\n")
        f.write("DOIs OK (EXISTE + CONTEXTO COMPATIVEL):\n")
        for d, detail in matched:
            f.write(f"- {d}  |  {detail}  |  {build_doi_url(d)}\n")

        f.write("\nDOIs SUSPEITOS (EXISTE, MAS REFERENCIA PODE NAO BATER):\n")
        for d, detail in suspicious:
            f.write(f"- {d}  |  {detail}  |  {build_doi_url(d)}\n")

        f.write("\nDOIs INCONCLUSIVOS (EXISTE, MAS NAO DEU PARA CONFIRMAR):\n")
        for d, detail in inconclusive:
            f.write(f"- {d}  |  {detail}  |  {build_doi_url(d)}\n")

        f.write("\nDOIs INVALIDOS / NAO ENCONTRADOS (NA CROSSREF):\n")
        for d, reason in invalid:
            f.write(f"- {d}  |  {reason}  |  {build_doi_url(d)}\n")


def write_csv_report(
    out_path: Path,
    matched: list[tuple[str, str]],
    suspicious: list[tuple[str, str]],
    inconclusive: list[tuple[str, str]],
    invalid: list[tuple[str, str]],
) -> None:
    with out_path.open("w", encoding="utf-8", newline="") as f:
        w = csv.writer(f, delimiter=";")
        w.writerow(["doi", "status", "detalhe", "link"])
        for d, detail in matched:
            w.writerow([d, "OK_MATCH", detail, build_doi_url(d)])
        for d, detail in suspicious:
            w.writerow([d, "SUSPEITO", detail, build_doi_url(d)])
        for d, detail in inconclusive:
            w.writerow([d, "INCONCLUSIVO", detail, build_doi_url(d)])
        for d, reason in invalid:
            w.writerow([d, "INVALIDO", reason, build_doi_url(d)])


def main() -> None:
    if len(sys.argv) < 2:
        print("Uso:")
        print('  python src/doi_audit.py "caminho_do_arquivo.docx|pdf|txt"')
        sys.exit(1)

    file_path = Path(sys.argv[1]).expanduser().resolve()
    if not file_path.exists():
        print("Arquivo nao encontrado:", file_path)
        sys.exit(1)

    ext = file_path.suffix.lower()
    if ext == ".docx":
        text = extract_text_from_docx(file_path)
    elif ext == ".pdf":
        text = extract_text_from_pdf(file_path)
    elif ext == ".txt":
        text = extract_text_from_txt(file_path)
    else:
        print("Formato nao suportado. Use .docx, .pdf ou .txt")
        sys.exit(1)

    doi_mentions = extract_doi_mentions(text)
    dois = [doi for doi, _ in doi_mentions]
    print(f"\nArquivo: {file_path.name}")
    print(f"DOIs encontrados: {len(dois)}\n")

    matched: list[tuple[str, str]] = []
    suspicious: list[tuple[str, str]] = []
    inconclusive: list[tuple[str, str]] = []
    invalid: list[tuple[str, str]] = []

    for doi, context in doi_mentions:
        ok, msg, metadata = doi_exists_crossref(doi)
        if ok:
            status, detail = reference_context_matches(doi, context, metadata)
            if status == "MATCH":
                matched.append((doi, detail))
                print("[OK]", doi, "|", detail)
            elif status == "SUSPICIOUS_MISMATCH":
                suspicious.append((doi, detail))
                print("[!]", doi, "|", detail)
            else:
                inconclusive.append((doi, detail))
                print("[?]", doi, "|", detail)
        else:
            invalid.append((doi, msg))
            print("[X]", doi, "|", msg)

    project_root = Path(__file__).resolve().parents[1]
    results_dir = project_root / "resultados"
    results_dir.mkdir(parents=True, exist_ok=True)

    txt_out = results_dir / f"{file_path.stem}.doi_audit.txt"
    csv_out = results_dir / f"{file_path.stem}.doi_audit.csv"

    write_txt_report(txt_out, file_path.name, matched, suspicious, inconclusive, invalid)
    write_csv_report(csv_out, matched, suspicious, inconclusive, invalid)

    print("\n=== RESUMO ===")
    print("OK (contexto compativel):", len(matched))
    print("Suspeitos (possivel referencia errada):", len(suspicious))
    print("Inconclusivos:", len(inconclusive))
    print("Invalidos/Nao encontrados:", len(invalid))
    print("Relatorios salvos em:")
    print(" -", txt_out)
    print(" -", csv_out)


if __name__ == "__main__":
    main()
