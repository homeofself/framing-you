import subprocess, numpy as np
import config
def read_alpha(path, W=config.W, H=config.H):
    """yield float32 alpha frames (HxW) from a ProRes 4444 alpha mov"""
    p = subprocess.Popen(["ffmpeg","-v","error","-i",path,"-vf","alphaextract,format=gray16le","-f","rawvideo","-"],stdout=subprocess.PIPE)
    fs = W*H*2
    while True:
        b = p.stdout.read(fs)
        if len(b) < fs: break
        yield np.frombuffer(b, np.uint16).reshape(H, W).astype(np.float32) / 65535.0
    p.wait()
def read_rgb(path, W=config.W, H=config.H):
    p = subprocess.Popen(["ffmpeg","-v","error","-i",path,"-f","rawvideo","-pix_fmt","rgb48le","-"],stdout=subprocess.PIPE)
    fs = W*H*6
    while True:
        b = p.stdout.read(fs)
        if len(b) < fs: break
        yield np.frombuffer(b, np.uint16).reshape(H, W, 3).astype(np.float32) / 65535.0
    p.wait()
