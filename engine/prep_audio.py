"""work/clean48.wav + clean16.wav: the source's audio as mono float (48 kHz for the mix, 16 kHz for transcription)."""
import subprocess
import config
for sr, out in ((48000, "clean48.wav"), (16000, "clean16.wav")):
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", config.SOURCE, "-vn", "-ac", "1", "-ar", str(sr), "-c:a", "pcm_f32le", out], check=True)
print("audio:", config.SOURCE)
