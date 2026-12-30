# Notices: what is under which licence

The code and documentation in this repository are under the **MIT licence** (`LICENSE`). Some parts are not, and some parts are
downloaded onto your computer from their makers when you install the editor or make your first video. Each licence below was checked
on 21 Dec 2026 on the project's own page (PyPI, Hugging Face, GitHub or npm).

## Not covered by the MIT licence

- **The Framing You name and logo.** The MIT licence covers the software, not the brand.
- **The example videos** in `engine/onboard/examples/` show Framing You's founder. They are here only to show the effects inside the
  onboarding. Don't reuse them elsewhere.
- **The fonts** in `profiles/_template/fonts/` are under the **SIL Open Font License 1.1**. Each font's licence file sits next to it:
  Caveat, Fraunces, Geist Mono, Instrument Serif, Inter, Manrope, Plus Jakarta Sans. The same licence covers Anton and Courier Prime in
  `engine/looks/fonts/`.
- **The backgrounds, marks and sounds** in `library/` are included with permission and keep their owners' rights. Use them in the videos you
  make with this editor. Don't pass them on, sell them or publish them on their own or in another library.
- **The style in `skills/framing-reality-shorts/`** is the founder's own. The MIT licence covers its scripts; the series card, its lettering,
  and its sounds and backgrounds are not yours to reuse or pass on. Its fonts are under the SIL Open Font License, next to each font.
- **YuNet face detection**, `models/face_detection_yunet_2023mar.onnx`, from OpenCV Zoo: MIT licence,
  Copyright (c) 2020 Shiqi Yu.

## Downloaded when you install or first use the editor

| Part | What it does | Licence |
|---|---|---|
| **MMS forced-alignment model** (Meta, through `torchaudio.pipelines.MMS_FA`) | times every spoken word | **CC-BY-NC 4.0: non-commercial use only.** See below. |
| Whisper large-v3 (OpenAI), as `mlx-community/whisper-large-v3-mlx` (Mac) or `Systran/faster-whisper-large-v3` (Windows) | transcription | MIT |
| U²-Net human segmentation (`u2net_human_seg.onnx`, published by rembg) | cuts you out from the background | U²-Net: Apache-2.0; rembg: MIT |
| HyperFrames 0.9.10 (HeyGen), fetched by `npx` | renders interface graphics and the cutout | Apache-2.0 |
| The Python packages in `setup/requirements.lock.txt` | everything else | permissive (MIT, BSD, Apache-2.0, ISC, MIT-CMU, Unlicense) |

The Python packages include:
- MIT: mlx-whisper, faster-whisper, CTranslate2, onnxruntime;
- BSD-style or Apache-2.0: PyTorch, torchaudio, NumPy, SciPy, OpenCV (Apache-2.0), MediaPipe (Apache-2.0), transformers
  (Apache-2.0), pypdf, pypdfium2;
- PyAV (BSD-3-Clause, Windows only; its wheels contain FFmpeg libraries under the LGPL);
- librosa (ISC), Pillow (MIT-CMU), PyYAML (MIT), yt-dlp (Unlicense).

PyMuPDF (AGPL) was removed: nothing in the editor used it.

### The word-timing model is non-commercial

The model that times every word is published by Meta under **CC-BY-NC 4.0**, which allows non-commercial use only. Framing You keeps it
because it times Romanian and English speech precisely. Framing You does not charge for the editor. Whether your own videos count as
non-commercial use (for example, videos that promote a business) is for you to judge. If you need a model licensed for commercial use,
ask your assistant to replace the aligner in `engine/align_auto.py`.

## Downloaded by the installer when your computer doesn't have them

On a Mac with Homebrew (BSD-2-Clause; its official installer is opened by `setup/homebrew.sh`) they come from it. Otherwise they go into
`.tools/`, unchanged, from the addresses in `setup/tools.txt`, and are not part of this repository:
- Python 3.11 (PSF licence), the python-build-standalone builds by Astral (their build scripts: MPL-2.0);
- Node.js: MIT;
- ffmpeg and ffprobe, the static builds published by the `ffmpeg-static` project: GPL-3.0-or-later.

## Inspiration

The looks in `engine/looks/` are our own code and drawings. Their ideas owe a lot to these open-source projects, with thanks:
- [ghost-editor](https://github.com/kurbaitaev/ghost-editor) by kurbaitaev, MIT;
- [claude-animation-skills](https://github.com/artemnovitckii/claude-animation-skills) by artemnovitckii, MIT;
- [facecammaxxing](https://github.com/aaksa/facecammaxxing) by aaksa, MIT, based on claude-video-effects by Vibha Ramprakash, MIT;
- [anidoodle](https://github.com/alexgreensh/anidoodle) by Alex Greenshpun, Apache-2.0.

## What you add

The reference videos, screenshots, photos, music and fonts that you add stay on your computer and keep their owners' rights. Reference
material is studied, never copied into your videos. Use only music, photos and fonts you have the right to use.
Photographs found with `./fyem photos` keep their own licence: the credit lines are in the project's `photos/CREDITS.txt`.
