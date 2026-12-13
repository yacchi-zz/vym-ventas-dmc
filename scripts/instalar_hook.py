import subprocess
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[1]
HOOK_ORIGEN = RAIZ / ".githooks" / "post-commit"


def instalar_hook() -> Path:
    resultado = subprocess.run(
        ["git", "rev-parse", "--git-path", "hooks"],
        cwd=RAIZ,
        check=True,
        capture_output=True,
        text=True,
        encoding="utf-8",
    )
    directorio_hooks = Path(resultado.stdout.strip())
    if not directorio_hooks.is_absolute():
        directorio_hooks = RAIZ / directorio_hooks
    destino = directorio_hooks.resolve() / "post-commit"
    contenido = HOOK_ORIGEN.read_bytes()

    if destino.exists() and destino.read_bytes() != contenido:
        raise FileExistsError(
            f"Ya existe un hook post-commit distinto; no se sobrescribió: {destino}"
        )

    destino.parent.mkdir(parents=True, exist_ok=True)
    destino.write_bytes(contenido)
    destino.chmod(0o755)
    print(f"Hook post-commit instalado en {destino}")
    return destino


if __name__ == "__main__":
    instalar_hook()
