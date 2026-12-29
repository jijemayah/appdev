# Build with:  pyinstaller pahina404.spec --noconfirm
# The result is dist/Pahina404/Pahina404.exe. Share the whole Pahina404 folder.

a = Analysis(
    ["main.py"],
    datas=[("data", "data"), ("assets", "assets"), ("CREDITS.md", ".")],
    excludes=["tkinter", "numpy", "pytest"],
)
exe = EXE(
    PYZ(a.pure), a.scripts, [],
    exclude_binaries=True,
    name="Pahina404",
    console=False,
    icon="assets/images/icon.ico",
)
COLLECT(exe, a.binaries, a.datas, name="Pahina404")
