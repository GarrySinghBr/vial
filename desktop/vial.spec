# PyInstaller build for the Vial desktop app.
#
# Build the UI first (npm run build in frontend/, which writes it into the
# Python package), install the backend with the desktop extra, then from this
# folder:
#
#     pyinstaller vial.spec --noconfirm
#
# Produces dist/Vial/ (Windows, Linux) or dist/Vial.app (macOS).
# ruff: noqa

import sys
from pathlib import Path

from PyInstaller.utils.hooks import collect_data_files, collect_submodules, copy_metadata

HERE = Path(SPECPATH)
ASSETS = HERE / "assets"

import vial_server

PACKAGE = Path(vial_server.__file__).parent
if not (PACKAGE / "static" / "index.html").exists():
    raise SystemExit("The UI isn't built: run `npm run build` in frontend/ first.")

datas = [
    (str(PACKAGE / "static"), "vial_server/static"),
    # Alembic loads migrations from files, not imports.
    (str(PACKAGE / "migrations"), "vial_server/migrations"),
]
datas += collect_data_files("vial_parser")  # the analyte catalog
datas += copy_metadata("vial-server") + copy_metadata("vial-parser")  # versions shown in the app

hiddenimports = (
    collect_submodules("uvicorn")
    + collect_submodules("vial_server")
    + ["vial_server.migrations.env"]
)

a = Analysis(
    [str(HERE / "launch.py")],
    pathex=[],
    datas=datas,
    hiddenimports=hiddenimports,
    # Development-only parts of the dependencies.
    excludes=["reportlab", "pytest", "tkinter", "vial_parser.synth"],
    noarchive=False,
)
pyz = PYZ(a.pure)

icon = str(ASSETS / ("icon.icns" if sys.platform == "darwin" else "icon.ico"))
exe = EXE(
    pyz,
    a.scripts,
    [],
    exclude_binaries=True,
    name="Vial",
    console=False,
    icon=icon,
)
coll = COLLECT(exe, a.binaries, a.datas, name="Vial")

if sys.platform == "darwin":
    from vial_server.app import __version__

    app = BUNDLE(
        coll,
        name="Vial.app",
        icon=icon,
        bundle_identifier="io.github.garrysinghbr.vial",
        version=__version__,
        info_plist={
            "CFBundleDisplayName": "Vial",
            "CFBundleShortVersionString": __version__,
            "NSHighResolutionCapable": True,
            "LSApplicationCategoryType": "public.app-category.medical",
        },
    )
