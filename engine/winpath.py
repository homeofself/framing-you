"""Windows: tools installed after a terminal opened (ffmpeg, node, git) are only on the PATH saved in the registry. Adds those
folders after the terminal's own, for this process and the ones it starts, however the editor was started."""
import os


def refresh():
    if os.name != "nt":
        return
    import winreg
    have = os.environ.get("PATH", "").split(os.pathsep)
    seen = {os.path.normcase(d.rstrip("\\/")) for d in have}
    for root, key in ((winreg.HKEY_LOCAL_MACHINE, r"SYSTEM\CurrentControlSet\Control\Session Manager\Environment"),
                      (winreg.HKEY_CURRENT_USER, "Environment")):
        try:
            with winreg.OpenKey(root, key) as k:
                saved = winreg.QueryValueEx(k, "Path")[0]
        except OSError:
            continue
        for d in os.path.expandvars(saved).split(os.pathsep):
            n = os.path.normcase(d.rstrip("\\/"))
            if d and n not in seen:
                seen.add(n); have.append(d)
    os.environ["PATH"] = os.pathsep.join(have)
