# Windows (beta)

Status (21 Dec 2026): the engine has Windows code paths, written and checked on a Mac, **not yet run on a Windows computer**. Until
the checklist below passes on a real Windows PC, the client guide calls Windows "beta".

## What changed for Windows

| Part | macOS (unchanged) | Windows |
|---|---|---|
| Launcher | `./fyem` | `fyem.cmd` in PowerShell or cmd, `./fyem` in Git Bash; double-click `Start Onboarding Process.cmd`. All of them re-read the saved PATH (`engine/winpath.py`), so tools installed after the assistant's terminal opened are found |
| Install | `setup/install.sh`, then `setup/install.py` | `setup/install.ps1` (checks the tools, makes `.venv`, warns about OneDrive and long paths), then the same `setup/install.py` (packages, HyperFrames, self-checks). Python 3.11, Node and ffmpeg, when missing, are downloaded into `.tools\` in fixed versions with verified checksums (`setup/tools.txt`): no winget, no administrator rights, no "Yes" prompt |
| Transcription | mlx-whisper, exactly the same call as before | faster-whisper (`engine/asr.py`): CUDA float16 only when an NVIDIA card **and** its cuBLAS 12 / cuDNN 9 libraries are found (the package ships neither, and without them CTranslate2 can stop the program at the first sentence), else the processor in int8; a card that fails mid-way starts again on the processor. Model `large-v3` from Hugging Face, no account. Style keys `transcribe.backend` (auto / mlx / faster-whisper) and `transcribe.faster_model` |
| Word timing | the CTC aligner (`align_auto.py`, torchaudio MMS_FA) | the same |
| Cutout | HyperFrames remove-background on CoreML | the same tool with `--device auto` (CUDA or the processor); style key `matte.device`; `npx` is found as `npx.cmd` |
| Text files | UTF-8 by default | `PYTHONUTF8=1` (set by `fyem.cmd`, `install.ps1` and `cli.py`), so Romanian diacritics are read and written as UTF-8 |
| Reference videos | `.venv/bin/yt-dlp` | `.venv\Scripts\yt-dlp.exe` |
| "Open the folder" | Finder | Explorer (`os.startfile`) |
| Packages | `requirements.lock.txt`: mlx, mlx-metal, mlx-whisper only on macOS | faster-whisper 1.2.1, ctranslate2 4.9.4, av 18.1.1, setuptools, colorama only off macOS |

Checked from the Mac: the whole lock resolves for `win_amd64` / Python 3.11 with Windows builds of every package and no pinned version
changed; the Mac install is unchanged (pip dry run: nothing to install); no Unix-only calls, no file paths inside ffmpeg filters, no
file names Windows forbids, format names already written as `9x16`. The rough cut, its review page, `doctor` and the handmade layer
were added later: their code was read for Mac-only calls (none found), and the lock file only lost packages since it was resolved.

## Not supported

- **Windows on ARM** (Snapdragon laptops): some video libraries have no ARM build. `install.ps1` stops with a message.
- **NVIDIA acceleration out of the box:** faster-whisper needs NVIDIA's cuBLAS and cuDNN libraries, which the installer doesn't add;
  without them it uses the processor (it says so once). PyTorch from PyPI is the processor build; the aligner is fast on it.
- **Projects inside OneDrive:** files kept online only break reading large videos. `install.ps1` warns.

## Test checklist on a Windows PC

Use a mid-range laptop **without** an NVIDIA card first (the common case), then one with. Write down each time and anything odd.

1. Fresh Windows user, no Python or Node. Give an AI assistant the public link and the sentence from the README. Does it follow
   `AGENTS.md`, install without any "Yes" prompt, ask for the materials one at a time, and repair errors itself ("When something fails") with
   one plain sentence to the creator, never switching off a security check?
2. `install.ps1 -What ro`: are the diacritics right, does it end with exit code 3 with nothing installed, and does double-clicking `Start Onboarding Process.cmd` ask before installing?
   Then `install.ps1 -Yes`: every line OK? How long? Disk used (`.venv`, `%USERPROFILE%\.cache\huggingface`, the npm cache)?
3. `.\fyem.cmd steps` prints the steps, and `./fyem steps` in Git Bash does too. In a terminal opened **before** the install,
   `.\fyem.cmd doctor` still finds ffmpeg and node.
4. `.\fyem.cmd onboard`: the v4 page opens; with a 30–60 s clip in Romanian with diacritics in what is said, and 5 screenshots; the two hand-offs through `.\fyem.cmd strategy`; the full previews render with sound and play in
   the browser; the eye test; "Finalizează" writes `style.yaml`, `brief.yaml` and the document with correct ă, â, î, ș, ț. Then
   `/v3`: "see it on my clip", the reference download, "open the folder" (Explorer).
5. A full video: `.\fyem.cmd new` + `run` on a 60 s phone clip (4K or 30 fps, to see the 25 fps copy made) with one photo card
   (so the cutout runs). Time each step from the log;
   compare captions and the cutout with the same clip done on the Mac.
6. Transcription quality in Romanian: faster-whisper large-v3 vs the Mac's mlx transcript of the same clip. If large-v3 is too slow
   on the processor, try `transcribe.faster_model: large-v3-turbo` and compare the words again.
7. A user name with a diacritic or a space (`C:\Users\Ștefan Pop`).
8. The same flow with Claude Code, Codex and Gemini CLI on Windows.
9. The rough cut from raw footage (`new --raw`, `cut --render`, `review`: the page opens, approve) and `.venv\Scripts\python
   setup\test_roughcut.py`, `test_handmade.py`, `test_windows.py`, `test_asr.py`, `test_phrases.py`, `test_legible.py`.
10. `fyem.cmd elements` with one element (HyperFrames renders a transparent page).

Then set the minimum spec and drop "beta" from the README and AGENTS.md that clients get.
