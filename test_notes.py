import pytest

import notes as app
from notes import NoteError, Notes
from search import singular


@pytest.fixture
def notes(tmp_path):
    folder = tmp_path / "notes"
    for name, text in {"router.md": "# Router\n\nHold the reset button for 10 seconds.",
                       "food/rice.txt": "Wash the rice.\n\nCook it for 12 minutes.",
                       ".git/config.txt": "hidden", "photo.jpg": "not a note"}.items():
        (folder / name).parent.mkdir(parents=True, exist_ok=True)
        (folder / name).write_text(text, encoding="utf-8")
    (tmp_path / "secret.txt").write_text("my password")
    return Notes(folder)


def test_only_notes_are_listed(notes):
    assert notes.names() == ["food/rice.txt", "router.md"]
    assert notes.read("food/rice.txt").startswith("Wash")


def test_nothing_outside_the_folder_can_be_read(notes, tmp_path):
    (notes.folder / "link.txt").symlink_to(tmp_path / "secret.txt")
    for name in ("../secret.txt", str(tmp_path / "secret.txt"), "food/../../secret.txt", "link.txt", ".git/config.txt", ""):
        with pytest.raises(NoteError, match="no note"):
            notes.read(name)
    assert "link.txt" not in notes.names()


def test_a_very_long_note_comes_in_parts(notes, monkeypatch):
    monkeypatch.setattr(app, "MAX_CHARS", 8)
    assert notes.read("router.md").startswith("# Router\n\n(This is part 1 of ")


def test_missing_folder(tmp_path):
    with pytest.raises(NoteError, match="no folder"):
        Notes(tmp_path / "nowhere")


def test_search_finds_the_right_paragraph(notes):
    assert notes.search("How long do I cook rice?")[0] == {"note": "food/rice.txt", "text": "Cook it for 12 minutes."}
    assert notes.search("reset button")[0]["note"] == "router.md"
    assert notes.search("holiday in Hunza") == [] and notes.search("?!") == []
    assert len(notes.search("rice router", limit=0)) == 1


def test_a_new_note_is_saved_once_and_only_in_the_folder(notes, tmp_path):
    assert notes.add("Shopping:  Eid 2027!", "Dates\n") == "shopping-eid-2027.md"
    assert notes.read("shopping-eid-2027.md") == "# Shopping: Eid 2027!\n\nDates\n"
    with pytest.raises(NoteError, match="already exists"):
        notes.add("shopping eid 2027", "other")
    assert notes.add("../../secret", "x") == "secret.md"
    assert notes.add("خریداری", "دودھ") == "خریداری.md"
    assert notes.add("CON", "x") == "con-note.md"
    assert sorted(p.name for p in tmp_path.iterdir()) == ["notes", "secret.txt"]
    for title, text in (("...", "x"), ("Title", "  ")):
        with pytest.raises(NoteError, match="needs a title"):
            notes.add(title, text)


def test_a_heading_is_shown_with_the_text_below_it(notes):
    assert app.passages("# Router\n\n## Reset\n\nHold the button.\n\nWait.\n\n# Empty") == [
        "# Router\n## Reset\nHold the button.", "Wait.", "# Empty"]
    assert app.passages("#1 is not a heading\n\ntext") == ["#1 is not a heading", "text"]
    assert notes.search("router")[0]["text"] == "# Router\nHold the reset button for 10 seconds."


def test_plural_and_singular_find_each_other(notes):
    assert notes.search("routers")[0]["note"] == "router.md"
    assert notes.search("minute")[0]["text"] == "Cook it for 12 minutes."
    assert [singular(w) for w in "batteries boxes watches classes buttons bus glass this gas news".split()] == [
        "battery", "box", "watch", "class", "button", "bus", "glass", "this", "gas", "new"]


def test_every_part_of_a_long_note_can_be_read_and_searched(tmp_path, monkeypatch):
    monkeypatch.setattr(app, "MAX_CHARS", 10)
    (tmp_path / "long.md").write_text("0123456789\n\nzebra crossing", encoding="utf-8")
    notes = Notes(tmp_path)
    assert "".join(notes.read("long.md", part).split("\n\n(This is")[0] for part in (1, 2, 3)) == "0123456789\n\nzebra crossing"
    assert notes.search("zebra")[0]["note"] == "long.md"
    with pytest.raises(NoteError, match="3 part"):
        notes.read("long.md", 4)


def test_accents_make_no_difference(notes):
    notes.add("Trip", "Meet at the Café Zürich.")
    assert notes.search("cafe zurich")[0]["note"] == "trip.md"


def test_notes_in_one_folder(notes):
    assert notes.inside("Food/") == ["food/rice.txt"] == notes.inside("\\food")
    assert notes.inside() == notes.names() and notes.inside("foo") == []


def test_outline_shows_headings_but_not_code_comments(notes):
    (notes.folder / "long.md").write_text("# Car\n\n## Oil ##\n\n```\n# not a heading\n```\n\n#hashtag\n## Tyres\n")
    assert notes.outline("long.md") == ["Car", "  Oil", "  Tyres"]
    with pytest.raises(NoteError, match="no note"):
        notes.outline("../secret.txt")


def test_tags(notes):
    notes.add("Trip", "Plan #travel and #Food. Colour #ff00aa, see page#top and issue #12.")
    (notes.folder / "food" / "tea.md").write_text("#food")
    assert notes.tags() == {"food": ["food/tea.md", "trip.md"], "travel": ["trip.md"]}
    assert notes.tags("#Travel") == {"travel": ["trip.md"]} and notes.tags("none") == {}


def test_a_wrong_name_gets_a_suggestion(notes):
    with pytest.raises(NoteError, match="Did you mean router.md?"):
        notes.read("Router")
    with pytest.raises(NoteError, match="Use list_notes"):
        notes.read("zzzz")
