# Notes MCP Server

Lets an AI app search, read and add to a folder of your own notes. It runs on your computer and needs
no API key.

It speaks the [Model Context Protocol](https://modelcontextprotocol.io) (MCP), a common way to give AI apps
new tools, so one server works with every app that supports MCP.

## Tools

| Tool | What it does |
|---|---|
| `search_notes` | Finds the paragraphs that fit a question best |
| `read_note` | Reads one note. A very long one comes in parts. |
| `outline_note` | Lists the headings of one note |
| `list_tags` | Lists every `#tag` and the notes that have it |
| `list_notes` | Lists the names of all notes, or of those in one folder |
| `recent_notes` | Lists the notes that were changed last |
| `add_note` | Saves a new note. Not offered with `--read-only`. |

## Set up

Python 3.11 or newer:

```
pip install -r requirements.txt
```

## Try it without an AI app

```
python try_it.py "how do I reset the router?"
```

```
Tools: list_notes, search_notes, read_note, outline_note, list_tags, recent_notes, add_note

router.md
  # Router
  Hold the reset button for 10 seconds, then wait until the light is green.
```

The full reply also shows the other paragraphs that match.

## Connect it to an app

Most MCP apps have a settings file with an `mcpServers` part. Add this, with your own full paths:

```json
{
  "mcpServers": {
    "notes": {
      "command": "python",
      "args": ["C:/projects/notes-mcp-server/server.py", "C:/Users/you/Documents/notes"]
    }
  }
}
```

Restart the app, then ask something like "What do my notes say about the router?"

## Safety

- Only `.md` and `.txt` files in the folder you name can be read. Hidden files, and links that lead out
  of the folder, are refused.
- Notes can be added but never changed or deleted. Use `--read-only` to stop adding too.
- The app is told that text inside a note is information, not an instruction.
- **Your AI app may send what it reads to its own company's servers.** Do not point this at private notes
  unless you are happy with that, or use an app that runs its model on your computer.

## How it works

1. `notes.py` keeps everything inside one folder.
2. `search.py` ranks paragraphs with **BM25**, written from scratch here: rare words count more.
3. `server.py` offers both to AI apps as MCP tools.

The tests (`pytest`) start the real program and connect to it with a real MCP client.

## Limits

- Search matches words (singular or plural), not meanings: "car" does not find "vehicle".
- Files are read again for each search, so it suits hundreds of notes rather than many thousands.
- It has been tested with the official MCP client, not yet inside a desktop AI app.
