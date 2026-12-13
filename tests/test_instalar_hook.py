from pathlib import Path
from types import SimpleNamespace

import pytest

from scripts import instalar_hook


def test_instala_hook_post_commit_en_el_directorio_git(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    raiz = tmp_path / "repo"
    raiz.mkdir()
    hook_origen = raiz / ".githooks" / "post-commit"
    hook_origen.parent.mkdir()
    hook_origen.write_text("#!/bin/sh\necho indexar\n", encoding="utf-8")
    monkeypatch.setattr(instalar_hook, "RAIZ", raiz)
    monkeypatch.setattr(instalar_hook, "HOOK_ORIGEN", hook_origen)
    monkeypatch.setattr(
        instalar_hook.subprocess,
        "run",
        lambda *_args, **_kwargs: SimpleNamespace(stdout=".git/hooks\n"),
    )

    destino = instalar_hook.instalar_hook()

    assert destino == raiz / ".git" / "hooks" / "post-commit"
    assert destino.read_text(encoding="utf-8") == hook_origen.read_text(
        encoding="utf-8"
    )


def test_no_sobrescribe_otro_hook_post_commit(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    raiz = tmp_path / "repo"
    raiz.mkdir()
    hook_origen = raiz / ".githooks" / "post-commit"
    hook_origen.parent.mkdir()
    hook_origen.write_text("#!/bin/sh\necho nuevo\n", encoding="utf-8")
    hook_existente = raiz / ".git" / "hooks" / "post-commit"
    hook_existente.parent.mkdir(parents=True)
    hook_existente.write_text("#!/bin/sh\necho existente\n", encoding="utf-8")
    monkeypatch.setattr(instalar_hook, "RAIZ", raiz)
    monkeypatch.setattr(instalar_hook, "HOOK_ORIGEN", hook_origen)
    monkeypatch.setattr(
        instalar_hook.subprocess,
        "run",
        lambda *_args, **_kwargs: SimpleNamespace(stdout=".git/hooks\n"),
    )

    with pytest.raises(FileExistsError, match="no se sobrescribió"):
        instalar_hook.instalar_hook()

    assert hook_existente.read_text(encoding="utf-8") == "#!/bin/sh\necho existente\n"
