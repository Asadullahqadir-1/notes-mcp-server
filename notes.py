"""A folder of .md and .txt notes. Nothing outside the folder can be read or written."""
from pathlib import Path

MAX_CHARS = 100_000


class NoteError(Exception):
    """Something the AI app should be told, such as a note that does not exist."""


class Notes:
    def __init__(self, folder):
        self.folder = Path(folder).resolve()
        if not self.folder.is_dir():
            raise NoteError(f"There is no folder called {folder}.")

    def _allowed(self, path: Path) -> bool:
        """Notes only: no hidden files, and no links that lead out of the folder."""
        inside = path.relative_to(self.folder)
        return (path.suffix.lower() in (".md", ".txt") and not any(p.startswith(".") for p in inside.parts)
                and path.is_file() and path.resolve().is_relative_to(self.folder))

    def names(self) -> list[str]:
        return sorted(p.relative_to(self.folder).as_posix() for p in self.folder.rglob("*") if self._allowed(p))

    def read(self, name: str) -> str:
        # Comparing with the real list means that "../secret.txt" or "C:/secret.txt" can never match
        if name not in self.names():
            raise NoteError(f"There is no note called {name}. Use list_notes to see the names.")
        text = (self.folder / name).read_text(encoding="utf-8-sig", errors="replace")
        return text if len(text) <= MAX_CHARS else text[:MAX_CHARS] + "\n\n(The rest was left out, because this note is very long.)"
