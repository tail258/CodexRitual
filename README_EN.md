<p align="center">
  <img src="logo.ico" alt="CodexRitual logo" width="120">
</p>

<h1 align="center">CodexRitual</h1>
<p align="center">
  <a href="README.md">简体中文</a> | <strong>English</strong>
</p>
<p align="center">
  <em>A code typing practice and comprehension assistant for developers</em>
  <br>
  Build a deeper understanding of program logic through deliberate typing and AI-powered explanations.
</p>

<p align="center">
  <img src="https://img.shields.io/badge/Python-3.8+-blue?style=flat-square&logo=python" alt="Python 3.8 or later">
  <img src="https://img.shields.io/github/license/tail258/CodexRitual?style=flat-square&color=6366f1" alt="MIT license">
  <img src="https://img.shields.io/badge/PRs-welcome-brightgreen?style=flat-square" alt="Pull requests welcome">
</p>

## Overview

CodexRitual helps developers study code by typing it character by character. It combines syntax-aware practice, immediate visual feedback, native input method support, and an optional AI tutor that can explain or annotate the current code sample.

## Features

### Syntax-aware practice

- Uses Pygments to distinguish executable logic, comments, and docstrings.
- Automatically skips comments and indentation so you can focus on the code itself.
- Supports Python, JavaScript, C, C++, Go, and other languages recognized by Pygments.

### Progressive syntax highlighting

- Provides light and dark themes inspired by familiar code editors.
- Reveals syntax colors as each character is entered correctly.
- Restores pending characters when you move backward through the exercise.

### AI tutor

- Connects to DeepSeek and other OpenAI-compatible APIs.
- Generates Chinese code annotations for the current exercise.
- Answers questions using the code displayed in the practice canvas as context.
- Allows custom API base URLs and model names.

### Local asset management

- Creates a persistent data directory at `Documents/CodexRitual_Data` on first launch.
- Keeps imported snippets, configuration, keyboard diagrams, and animations outside the application bundle.
- Supports native input methods, including Chinese IME composition.

## Requirements

| Dependency | Purpose |
| --- | --- |
| Python 3.8 or later | Runtime |
| PyQt6 | Desktop interface |
| Pygments | Lexing and syntax highlighting |
| openai | OpenAI-compatible AI API client |

## Installation

Clone the repository:

```bash
git clone https://github.com/tail258/CodexRitual.git
cd CodexRitual
```

Create a virtual environment:

```bash
python -m venv venv
```

Activate it on Windows PowerShell:

```powershell
.\venv\Scripts\Activate.ps1
```

Activate it on macOS or Linux:

```bash
source venv/bin/activate
```

Install the dependencies and launch the application:

```bash
pip install PyQt6 pygments openai
python main.py
```

### Windows executable

If you have a packaged `CodexRitual.exe`, launch it directly. On first run, CodexRitual creates its configuration and resource folders under `Documents\CodexRitual_Data`.

## Usage

### Start a typing exercise

1. Select a source file from the exercise list at the top of the window.
2. Type the displayed code in order.
3. Press `Tab` to advance through indentation spaces.
4. Use the keyboard sidebar to display a preferred keyboard layout and fingering guide.

### Configure the AI tutor

1. Open **Settings**.
2. Enter the API key for DeepSeek or another OpenAI-compatible provider.
3. Set the provider's base URL and model name when necessary.
4. Use **Generate annotations** to create an annotated copy of the current snippet, or ask a question in the AI panel.

### Import custom code

Use either method:

- Copy source files into `Documents/CodexRitual_Data/assets/snippets`.
- Open **Settings** and choose the local file import action.

## Project structure

```text
CodexRitual/
├── assets/                 Bundled snippets, keyboard diagrams, and animations
├── core/
│   ├── ai_bridge.py        Background AI requests
│   └── typing_logic.py     Lexing and per-character typing map
├── data/                   Default prompts and quotations
├── gui/
│   ├── editor_widget.py    Interactive code practice canvas
│   ├── main_window.py      Main window and application workflow
│   └── theme_manager.py    Themes and persistent configuration
└── main.py                 Application entry point
```

## Customization

- Edit `data/ai_skill.txt` to change the annotation prompt and tutor behavior.
- Edit the color mappings in `gui/theme_manager.py` to create a custom theme.
- Add source files, keyboard diagrams, or GIF animations to the corresponding folders in the user data directory.

## License

CodexRitual is released under the [MIT License](LICENSE).
