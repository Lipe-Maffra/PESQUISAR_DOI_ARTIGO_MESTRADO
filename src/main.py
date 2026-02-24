import subprocess
import sys
from pathlib import Path


def main() -> None:
    """
    Shortcut: run the auditor for a file inside the 'trabalho' folder.
    Usage:
      python src/main.py dissertacao.docx
    or:
      python src/main.py "meu arquivo.docx"
    """
    if len(sys.argv) < 2:
        print("Uso:")
        print("  python src/main.py <nome_do_arquivo_em_trabalho>")
        print('Exemplo: python src/main.py "dissertacao.docx"')
        sys.exit(1)

    project_root = Path(__file__).resolve().parents[1]
    work_dir = (project_root / "trabalho").resolve()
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

    cmd = [sys.executable, str(project_root / "src" / "doi_audit.py"), str(target)]
    subprocess.run(cmd, check=False)


if __name__ == "__main__":
    main()
