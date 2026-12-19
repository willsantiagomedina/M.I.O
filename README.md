<h1 align="center"><img src="docs/images/mio.svg" width="100%" alt="M.I.O."></h1>

<p align="center">
  <strong>A voice assistant for macOS.</strong><br>
  Say "Hey Mio" to ask a question or open an app.
</p>

<p align="center">
  <a href="#setup">Setup</a> &nbsp;·&nbsp;
  <a href="#first-conversation">Try it</a> &nbsp;·&nbsp;
  <a href="#local-files">Local files</a> &nbsp;·&nbsp;
  <a href="#troubleshooting">Help</a>
</p>

## How MIO answers

MIO stands for Machine Intelligence Operations. The [voice assistant](mio.py) sends audio to Google for English transcription, even while listening for wake words. It needs an internet connection.

- For requests like "What time is it?" or "Open Calculator," Python handles the transcript on your Mac.
- For general questions, MIO sends your text and saved profile to Mistral through a local Ollama server.
- MIO prints the answer and reads it aloud with the macOS `say` command.

> [!WARNING]
> MIO can run spoken shell commands without confirmation. A nearby voice or recording could trigger a command. Quit MIO before leaving your Mac unattended.

## Setup

You need a Mac with a microphone, Homebrew, and the Xcode Command Line Tools. These instructions use Python 3.11 with the versions in [requirements.txt](requirements.txt).

### Install the dependencies

```sh
brew install python@3.11 portaudio flac ollama
git clone https://github.com/willsantiagomedina/M.I.O.git ~/dev/M.I.O
cd ~/dev/M.I.O
python3.11 -m venv venv
source venv/bin/activate
CFLAGS="-I$(brew --prefix portaudio)/include" \
LDFLAGS="-L$(brew --prefix portaudio)/lib" \
python -m pip install -r requirements.txt
```

### Start Ollama

If Ollama is already running, skip this command. Otherwise, leave the server running in its own terminal.

```sh
ollama serve
```

In a second terminal, download the model once.

```sh
ollama pull mistral
```

### Start MIO

MIO reads and writes files in the current directory. Use a separate folder so you start with a fresh profile and keep your changes out of Git.

```sh
mkdir -p ~/.local/share/mio
cd ~/.local/share/mio
~/dev/M.I.O/venv/bin/python ~/dev/M.I.O/mio.py
```

Allow microphone access when macOS asks. Stay quiet during calibration, then wait for the startup greeting.

## First conversation

1. Say **"Hey Mio"** and wait for MIO to greet you.
2. Ask **"What time is it?"** to check speech recognition and playback.
3. When the terminal says **Conversational mode**, ask **"Why does the moon shine?"** to try Mistral without repeating the wake word.

When MIO returns to standby, say "Hey Mio" again. Press <kbd>Q</kbd> in the terminal to quit, or say "goodbye" while MIO is listening for a command.

| Try saying | What happens |
| --- | --- |
| "Open Calculator" | macOS launches Calculator. |
| "Remember that I prefer short answers" | MIO adds the preference to your profile for future model prompts. |
| "Show learning stats" | MIO reports wake word counts and response preferences. |
| "Search for lunar phases" | Your browser opens a Google search. |

## Local files

With the startup commands above, these files live in `~/.local/share/mio`.

| File | Contents |
| --- | --- |
| `user_profile.txt` | Plain text that MIO includes in model prompts. Edit it to correct or remove a preference. |
| `wake_word_stats.json` | Counts for each recognized wake phrase. |
| `emotional_tendencies.json` | Interaction counts and tone preferences. |
| `mio_state.json` | Whether MIO is speaking. |

## Troubleshooting

- **No microphone input.** Open **System Settings → Privacy & Security → Microphone**. Enable your terminal app, restart it, then [start MIO](#start-mio) again.
- **MIO tells the time but cannot answer a question.** Run `ollama list` and check for `mistral`. MIO expects the server at `http://localhost:11434`.
- **You see replies but hear nothing.** Run `say -v Karen "Hello"` to check the voice MIO uses.
- **System information is unavailable.** To enable battery, memory, and CPU queries, run `~/dev/M.I.O/venv/bin/python -m pip install psutil`.

[Apache License 2.0](LICENSE)
