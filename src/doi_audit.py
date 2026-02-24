import csv
import sys
from pathlib import Path

from docx import Document
from pypdf import PdfReader

from doi_utils import extract_dois, doi_exists_crossref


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


def write_txt_report(out_path: Path, file_name: str, valid: list[str], invalid: list[tuple[str, str]]) -> None:
    with out_path.open("w", encoding="utf-8") as f:
        f.write(f"Arquivo: {file_name}\n\n")
        f.write("DOIs VALIDOS (Crossref 200):\n")
        for d in valid:
            f.write(f"- {d}\n")

        f.write("\nDOIs INVALIDOS / NAO ENCONTRADOS:\n")
        for d, reason in invalid:
            f.write(f"- {d}  |  {reason}\n")


def write_csv_report(out_path: Path, valid: list[str], invalid: list[tuple[str, str]]) -> None:
    with out_path.open("w", encoding="utf-8", newline="") as f:
        w = csv.writer(f, delimiter=";")
        w.writerow(["doi", "status", "detalhe"])
        for d in valid:
            w.writerow([d, "VALIDO", "OK"])
        for d, reason in invalid:
            w.writerow([d, "INVALIDO", reason])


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

    dois = extract_dois(text)
    print(f"\nArquivo: {file_path.name}")
    print(f"DOIs encontrados: {len(dois)}\n")

    valid: list[str] = []
    invalid: list[tuple[str, str]] = []

    for doi in dois:
        ok, msg = doi_exists_crossref(doi)
        if ok:
            valid.append(doi)
            print("[OK]", doi)
        else:
            invalid.append((doi, msg))
            print("[X]", doi, "|", msg)

    txt_out = file_path.with_suffix(".doi_audit.txt")
    csv_out = file_path.with_suffix(".doi_audit.csv")

    write_txt_report(txt_out, file_path.name, valid, invalid)
    write_csv_report(csv_out, valid, invalid)

    print("\n=== RESUMO ===")
    print("Validos:", len(valid))
    print("Invalidos/Nao encontrados:", len(invalid))
    print("Relatorios salvos em:")
    print(" -", txt_out)
    print(" -", csv_out)


if __name__ == "__main__":
    main()
