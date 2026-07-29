<p align="center">
  <img src="logo.ico" alt="CodexRitual logo" width="120">
</p>

<h1 align="center">CodexRitual</h1>
<p align="center">
  <a href="README.md">简体中文</a> | <strong>English</strong>
</p>

CodexRitual is a local code-typing practice tool built with PyQt6. It displays a source file, accepts input in sequence, and colors each character according to the input result. Optional AI features use an OpenAI-compatible API for code questions and annotated copies.

## Implemented features

### Code typing practice

- Reads UTF-8 source files from the user data directory.
- Uses Pygments for syntax categories and skips comments and docstrings.
- Shows syntax colors for correct input and error colors for incorrect input. Incorrect input still advances the exercise.
- Skips spaces immediately following a correctly entered newline.
- Processes Tab only when the current target is indentation made of spaces, up to four spaces per key press.
- Supports moving back to the previous practice character.
- Accepts committed text from input methods such as Chinese IME without rendering pre-edit text.
- Shows elapsed time, attempted characters, errors, and input accuracy on completion.

### Interface and local resources

- Provides light and dark themes and configurable window opacity.
- Displays bundled keyboard diagrams, completion GIFs, and programming quotes.
- Imports local source files from the settings dialog and confirms before overwriting a file with the same name.
- Creates `CodexRitual_Data` under the system Documents directory.
- Restores missing bundled resources without overwriting existing user files.

Recognized exercise file extensions:

```text
.py .js .ts .jsx .tsx .c .h .cpp .hpp .java .go .rs
.html .css .sql .sh .txt
```

### Optional AI features

- Configures an API key, base URL, and model name.
- Uses an OpenAI-compatible Chat Completions endpoint.
- Sends the complete code currently shown in the canvas as context for each question.
- Generates an annotated copy under a new file name without overwriting earlier copies.
- Stores the API key in the operating system credential store when available. If it is unavailable, the application warns before falling back to the local configuration file.

AI output is checked only for empty content and an outer Markdown code fence. It is not validated for syntax correctness. Confirm provider compatibility, cost, and source-code privacy requirements before use.

## Requirements

- Python 3.8 or later
- Dependencies listed in `requirements.txt`

## Run from source

```bash
git clone https://github.com/tail258/CodexRitual.git
cd CodexRitual

python -m venv venv
```

Windows PowerShell:

```powershell
.\venv\Scripts\Activate.ps1
pip install -r requirements.txt
python main.py
```

macOS or Linux:

```bash
source venv/bin/activate
pip install -r requirements.txt
python main.py
```

The repository currently has no reproducible standalone executable build configuration. Running from source is the documented path.

## Usage

1. Select an exercise file from the top combo box.
2. Type the displayed content in order. Incorrect characters are marked, but the position continues to advance.
3. Use Backspace to return to the previous practice character and Tab at indentation.
4. Review timing and input statistics after completion.
5. Use Settings to import code, change the theme, or configure an AI endpoint.

The default user data structure is:

```text
System Documents/CodexRitual_Data/
├── assets/
│   ├── animations/
│   ├── keyboards/
│   └── snippets/
└── data/
    ├── ai_skill.txt
    ├── config.json
    └── quotes.json
```

## Source layout

```text
core/
├── ai_bridge.py
├── credential_store.py
├── practice_session.py
├── resource_manager.py
├── snippet_repository.py
└── typing_logic.py

gui/
├── dialogs.py
├── editor_widget.py
├── main_window.py
└── theme_manager.py
```

## Tests

```bash
python -m unittest discover -s tests -v
```

Tests cover the core practice state, code-fence cleanup, Pygments mapping, credential fallback, resource initialization, snippet storage, and selected offscreen GUI behavior.

## Current limitations

- No persistent practice history, courses, or review schedule.
- Each AI question uses only the current code and current question; chat history is not retained.
- Annotated AI output has no syntax validation or diff preview.
- Source files are read as UTF-8.
- A standalone executable has not been fully packaged and tested.

## License

[MIT License](LICENSE)
