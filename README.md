# BOOBS · Prompt studio

BOOBS is a personal Windows app that turns a brief, a reference picture, or both into prompts for a separate image or video generator.

![BOOBS desktop studio with video and image modes](docs/studio.png)

## Start

Use Windows x64 with Python 3.11 or newer, including `python.exe` and `pythonw.exe` on PATH. The app uses the standard library. Microsoft Edge or Chrome opens a standalone window, with a default browser fallback.

1. Clone this repository and open the folder in VS Code.
2. Double-click **Setup.cmd** once. It downloads about 3 GB of pinned model files and llama.cpp, checks SHA-256 hashes and opens BOOBS. Allow about 6 GB of free disk space for download and assembly. If interrupted, run setup again to reuse finished chunks.
3. Wait for the model indicator to turn green. Choose **Video prompt** or **Image prompt**.
4. Write a brief or add a photo with **+**, drag and drop, paste, or **Ctrl+U**. Use **Enter** to generate and **Shift+Enter** for a new line.
5. Copy an individual section or the entire result. Ask for changes in the same chat, or switch modes to reuse the current reference.

For later sessions use **Start.cmd**, the VS Code Python debugger, or `python agent.py`. The app listens on [127.0.0.1:18467](http://127.0.0.1:18467). No API key, subscription or online inference service is required. CPU inference speed depends on the machine.

### Keyboard and availability

- **Ctrl+Alt+A** opens the studio. If it is already assigned, the app tries **Ctrl+Alt+Shift+A**. Check the active binding in the sidebar. Most keyboards handle Fn in firmware. If your keyboard supports macros, map Fn+A to the active binding.
- **Ctrl+K** searches your chat history. **Ctrl+U** opens the image picker.
- Closing the app window leaves the local process and shortcut running. **Settings → Quit local agent** shuts them down.
- To start in the background at Windows sign-in, run `./StartAtLogin.ps1` in PowerShell from this folder. Undo with `./StartAtLogin.ps1 -Remove`. These commands manage one shortcut in the current user's Startup folder.
- Availability requires the computer to remain powered on, awake and signed in. GitHub stores the source and helper weights. It does not run the model.

## What each mode produces

| Mode | Result |
| --- | --- |
| Video prompt | A shot description, timed action, lens and camera placement, camera movement, physical effects and continuity directions |
| Image prompt | A positive prompt covering the composition and look, plus a separate negative prompt tailored to the subject |

Try “A glass marble rolls across a wooden table and taps a second marble.” Choose a low angle and dolly in. For a follow-up, try “Keep the composition and make it blue hour.”

Camera placement and physical behavior are creative directions. Review them before rendering. A single picture cannot establish exact lens settings, hidden geometry or real-world forces. Generators differ in how they interpret negative prompts and camera instructions.

## Local data

- The browser decodes PNG, JPEG, WebP, BMP or GIF, takes a still frame, scales the long side to at most 1,024 pixels and re-encodes it as JPEG on white. The app sends these pixels to the loopback service without the original filename or EXIF fields.
- A reference stays attached for follow-ups until removed or the chat changes. Reattach it after reopening a chat. Text history, including generated descriptions of your references, lives in this browser's local storage. Use the delete button or **Settings → Clear chat history** to erase it.
- Inference runs on loopback. The app has no analytics, remote prompt API or automatic training on personal chats. Only setup and optional retraining fetch public assets. Keep the service local and avoid exposing its ports to other people.
- The context window, memory, inference speed and browser storage are finite. A long or complex brief can need shortening. The model can make mistakes.

## Models and development

The base model is [Qwen3-VL-4B-Instruct](https://huggingface.co/Qwen/Qwen3-VL-4B-Instruct) under Apache 2.0. Setup gets Qwen's [official GGUF release](https://huggingface.co/Qwen/Qwen3-VL-4B-Instruct-GGUF) and the [llama.cpp Windows CPU runtime](https://github.com/ggml-org/llama.cpp/releases/tag/b13880). Both stay under the ignored `.runtime/` folder. Two trained cue classifiers are included in Git. See [the model card](MODEL_CARD.md) for data, evaluation and limitations.

| File | Purpose |
| --- | --- |
| `web/` | Interface, browser history and reference processing |
| `agent.py`, `desktop.py` | Local server, inference process, Windows shortcut and launcher |
| `prompts.py` | Mode instructions, controls, JSON schemas and response checks |
| `scene.py`, `train.py` | Cue inference and reproducible training |
| `setup_model.py` | Pinned sources, resumable downloads and checksum verification |

Run `python -m unittest -v` for local tests. The UI uses [Public Sans](https://github.com/uswds/public-sans) under the [SIL Open Font License](web/OFL.txt).
