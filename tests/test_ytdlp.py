"""Which yt-dlp jamkey uses, and how it gets a newer one, with made-up packages and a made-up Homebrew. No internet."""
import io, json, os, pathlib, sys, tempfile, threading, zipfile
TMP = pathlib.Path(tempfile.mkdtemp()).resolve(); BREW = TMP / "brew"; BREW.mkdir(); os.environ.update(JAMKEY_BREW=str(BREW), JAMKEY_SETTINGS=str(TMP / "settings.json"), PATH="/usr/bin:/bin")
sys.path.insert(0, str(pathlib.Path(__file__).parent.parent / "helper"))
import beatfiles, ytdlp

def tool(path, says, works=True): path.write_text(f"#!/bin/sh\necho {says}\nexit {int(not works)}\n"); path.chmod(0o755)
def brew(version, works=True):
    for t in ("yt-dlp", "deno", "ffmpeg"): tool(BREW / t, version, works or t != "ffmpeg")

def package(version, works=True):
    """All three in one, as pip would get them."""
    path = TMP / f"yt_dlp-{version}-py3-none-any.whl"; info, data = f"yt_dlp-{version}.dist-info", f"yt_dlp-{version}.data/scripts"
    with zipfile.ZipFile(path, "w") as z:
        def put(name, text): i = zipfile.ZipInfo(name); i.external_attr = 0o100755 << 16; z.writestr(i, text)
        put(f"{info}/METADATA", f"Metadata-Version: 2.1\nName: yt-dlp\nVersion: {version}\n"); put(f"{info}/WHEEL", "Wheel-Version: 1.0\nGenerator: x\nRoot-Is-Purelib: true\nTag: py3-none-any\n"); put(f"{info}/RECORD", "")
        for t in ("yt-dlp", "deno"): put(f"{data}/{t}", f"#!/bin/sh\necho {version}\n" + ("" if works or t == "yt-dlp" else "exit 1\n"))
        put("imageio_ffmpeg/binaries/ffmpeg-macos-v1", "#!/bin/sh\necho 1\n")
    ytdlp.PACKAGES = (str(path),); ytdlp.latest = lambda: version

def new_mac(name):
    env = TMP / name; env.mkdir(); os.environ["PATH"] = os.environ["PATH"].replace(str(ytdlp.OWN), str(env / "yt-dlp")); ytdlp.ENV, ytdlp.OWN = env, env / "yt-dlp"; return env
copies = lambda env: sorted(p.name for p in env.glob("yt-dlp-*"))

def test_latest():
    real = ytdlp.urllib.request.urlopen
    try:
        for needs, version in ((">=3.11", "2027.1.5"), (">=3.99", "0"), (None, "2027.1.5")): ytdlp.urllib.request.urlopen = lambda *a, **k: io.BytesIO(json.dumps({"info": {"version": "2027.1.5", "requires_python": needs}}).encode()); assert ytdlp.latest() == version
    finally: ytdlp.urllib.request.urlopen = real

def test_homebrews():
    env = new_mac("a"); brew("2026.12.01"); package("2026.12.1"); ytdlp.refresh(own=True); assert not ytdlp.OWN.exists()  # the same version, written otherwise
    package("2026.12.10"); ytdlp.refresh(own=False); assert not ytdlp.OWN.exists()  # only a bit old: YouTube still accepts it
    ytdlp.refresh(own=True); assert ytdlp.version() == "2026.12.10" and (BREW / "yt-dlp").read_text().split()[2] == "2026.12.01" and len(copies(env)) == 1  # Homebrew's is as it was
    new_mac("b"); brew("2027.01.01", works=False); assert ytdlp.version() is None; ytdlp.refresh(own=False); assert ytdlp.version() == "2026.12.10"  # its ffmpeg is broken

def test_our_own():
    env = new_mac("c"); brew("0", works=False); package("2026.1.5"); ytdlp.refresh(own=False); first = copies(env)
    package("2026.2.1", works=False)
    try: ytdlp.refresh(own=False); assert False
    except Exception: assert ytdlp.version() == "2026.1.5" and copies(env) == first  # the new one doesn't work: the one before stays
    package("2026.2.2"); ytdlp.refresh(own=False); assert ytdlp.version() == "2026.2.2" and len(copies(env)) == 2  # a download may be using the old one
    ytdlp.latest = lambda: 1 / 0; assert ytdlp.version() == "2026.2.2"; ytdlp.APP = TMP / "app"; old = ytdlp.APP / "python"; old.mkdir(parents=True); os.utime(old, (1, 1))
    ytdlp.tidy(); assert copies(env) == [ytdlp.OWN.resolve().name] and ytdlp.version() == "2026.2.2" and not old.exists()

def test_a_refused_beat():
    assert not ytdlp.refused.is_set() and beatfiles.download("a" * 11, str(TMP), ("x",), lambda *a: None) is None and ytdlp.refused.is_set()
    t = threading.Thread(target=ytdlp.watch, daemon=True); t.start(); t.join(5); assert not t.is_alive()  # a test isn't the installed jamkey: it updates nothing

if __name__ == "__main__":
    for n, f in list(globals().items()):
        if n.startswith("test_"): f(); print("ok  ", n)
