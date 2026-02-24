import subprocess
import sys
from pathlib import Path


SUPPORTED_EXTENSIONS = {".docx", ".pdf", ".txt"}


def run_audit(project_root: Path, target: Path) -> None:
    cmd = [sys.executable, str(project_root / "src" / "doi_audit.py"), str(target)]
    subprocess.run(cmd, check=False)


def get_supported_files(work_dir: Path) -> list[Path]:
    return sorted(
        [
            p
            for p in work_dir.iterdir()
            if p.is_file() and p.suffix.lower() in SUPPORTED_EXTENSIONS
        ],
        key=lambda p: p.name.lower(),
    )


def main() -> None:
    """
    Shortcut: run the auditor for a file inside the 'trabalho' folder.
    Usage:
      python src/main.py dissertacao.docx
    or:
      python src/main.py "meu arquivo.docx"
    """
    project_root = Path(__file__).resolve().parents[1]
    work_dir = (project_root / "trabalho").resolve()

    if len(sys.argv) >= 2:
        target = (work_dir / sys.argv[1]).resolve()

        try:
            target.relative_to(work_dir)
        except ValueError:
            print("Caminho invalido: o arquivo deve estar dentro da pasta 'trabalho'.")
            sys.exit(1)

        if not target.exists() or not target.is_file():
            print("Arquivo nao encontrado em:", target)
            print("Dica: coloque o arquivo dentro da pasta 'trabalho' ou confira o nome.")
            sys.exit(1)

        run_audit(project_root, target)
        return

    files = get_supported_files(work_dir)
    if not files:
        print("Nenhum arquivo .docx, .pdf ou .txt foi encontrado na pasta 'trabalho'.")
        print("Uso manual:")
        print("  python src/main.py <nome_do_arquivo_em_trabalho>")
        sys.exit(1)

    if len(files) == 1:
        print(f"Arquivo detectado automaticamente: {files[0].name}")
    else:
        print(f"Foram detectados {len(files)} arquivos. Processando todos automaticamente.")
        for f in files:
            print(" -", f.name)

    for f in files:
        run_audit(project_root, f)


if __name__ == "__main__":
    main()
