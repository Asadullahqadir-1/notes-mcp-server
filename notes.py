"""A folder of .md and .txt notes. Nothing outside the folder can be read or written."""
import difflib
import re
from datetime import datetime
from pathlib import Path

from search import rank

MAX_CHARS = 100_000
# Windows cannot create files with these names
WINDOWS_NAMES = {"con", "prn", "aux", "nul", *(f"{n}{i}" for n in ("com", "lpt") for i in range(1, 10))}


class NoteError(Exception):
    """Something the AI app should be told, such as a note that does not exist."""


def passages(text: str) -> list[str]:
    """The paragraphs of a note, each with the headings right above it. A heading alone answers nothing."""
    result, headings = [], []
    for paragraph in filter(None, (p.strip() for p in re.split(r"\n\s*\n", text))):
        headings.append(paragraph)
        if not all(re.match(r"#{1,6}\s", line) for line in paragraph.splitlines()):
            result.append("\n".join(headings))
            headings = []
    return result + (["\n".join(headings)] if headings else [])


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

    def inside(self, folder: str = "") -> list[str]:
        """The notes in one folder and the folders inside it, or all notes."""
        start = folder.replace("\\", "/").strip("/")
        return [name for name in self.names() if not start or name.lower().startswith(start.lower() + "/")]

    def _whole(self, name: str) -> str:
        return (self.folder / name).read_text(encoding="utf-8-sig", errors="replace")

    def read(self, name: str, part: int = 1) -> str:
        # Comparing with the real list means that "../secret.txt" or "C:/secret.txt" can never match
        if name not in self.names():
            close = difflib.get_close_matches(name.lower(), self.names(), 3, 0.5)
            hint = f"Did you mean {' or '.join(close)}?" if close else "Use list_notes to see the names."
            raise NoteError(f"There is no note called {name}. {hint}")
        text = self._whole(name)
        parts = max(1, -(-len(text) // MAX_CHARS))
        if not 1 <= part <= parts:
            raise NoteError(f"{name} has {parts} part(s).")
        text = text[(part - 1) * MAX_CHARS:part * MAX_CHARS]
        return text if parts == 1 else f"{text}\n\n(This is part {part} of {parts}, because the note is very long.)"

    def outline(self, name: str) -> list[str]:
        """The headings of a note, indented by level, so an app can see what is in a long note before it reads it."""
        self.read(name)  # refuses anything that is not a note
        found, code = [], False
        for line in self._whole(name).splitlines():
            code ^= line.lstrip().startswith("```")  # a # inside a block of code is a comment, not a heading
            if not code and (m := re.match(r"(#{1,6})\s+(.+?)\s*#*$", line)):
                found.append("  " * (len(m[1]) - 1) + m[2])
        return found

    def search(self, question: str, limit: int = 5) -> list[dict[str, str]]:
        """The paragraphs that fit the question best, each with the name of its note."""
        found = []
        for name in self.names():
            found += [{"note": name, "text": text[:1000]} for text in passages(self._whole(name))]
        # The name is searched too, so "router" finds router.md even if the text does not say it
        best = rank([f"{re.sub(r'[/_.-]', ' ', f['note'])} {f['text']}" for f in found], question)
        return [found[position] for _, position in best[:max(1, min(limit, 20))]]

    def tags(self, tag: str = "") -> dict[str, list[str]]:
        """Every #tag with its notes, or only one tag. Colours such as #ff0000 and links such as page#top are not tags."""
        found: dict[str, list[str]] = {}
        for name in self.names():
            for word in sorted({w.lower() for w in re.findall(r"(?<![\w/#&])#([^\W\d_][\w-]*)", self._whole(name))}):
                if not re.fullmatch(r"[0-9a-f]{6}", word):
                    found.setdefault(word, []).append(name)
        wanted = tag.lower().lstrip("#")
        return {k: found[k] for k in sorted(found) if not wanted or k == wanted}

    def recent(self, limit: int = 5) -> list[dict[str, str]]:
        """The notes that were changed last, newest first."""
        changed = sorted(((self.folder / name).stat().st_mtime, name) for name in self.names())[::-1]
        return [{"note": name, "changed": datetime.fromtimestamp(time).strftime("%Y-%m-%d %H:%M")}
                for time, name in changed[:max(1, min(limit, 20))]]

    def add(self, title: str, text: str) -> str:
        """Save a new note and return its name. An existing note is never changed."""
        stem = re.sub(r"[^\w]+", "-", title.lower()).strip("-_")[:60]
        if not stem or not text.strip():
            raise NoteError("A note needs a title and some text.")
        if stem in WINDOWS_NAMES:
            stem += "-note"
        if len(text) > MAX_CHARS:
            raise NoteError("That text is too long for one note.")
        name = f"{stem}.md"
        try:
            with (self.folder / name).open("x", encoding="utf-8") as file:
                file.write(f"# {' '.join(title.split())}\n\n{text.strip()}\n")
        except FileExistsError:
            raise NoteError(f"{name} already exists. Choose another title.") from None
        return name
