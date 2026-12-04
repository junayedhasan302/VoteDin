# -*- mode: python ; coding: utf-8 -*-
from PyInstaller.utils.hooks import collect_submodules, collect_data_files

hidden_imports = []
for pkg in [
    'django', 'waitress', 'whitenoise', 'dotenv', 'PIL', 'reportlab',
    'webview', 'clr_loader', 'pythonnet',
    'votedin_project', 'core', 'accounts', 'voters', 'elections',
    'candidates', 'eligibility', 'voting', 'results', 'notifications', 'audit',
]:
    hidden_imports += collect_submodules(pkg)

datas = [
    ('templates', 'templates'),
    ('static', 'static'),
    ('.env.example', '.'),
]
for pkg in ['django', 'reportlab', 'webview']:
    datas += collect_data_files(pkg)

a = Analysis(
    ['desktop_launcher.py'],
    pathex=['.'],
    binaries=[],
    datas=datas,
    hiddenimports=hidden_imports,
    hookspath=[],
    hooksconfig={},
    runtime_hooks=[],
    excludes=['matplotlib', 'numpy', 'pandas', 'tkinter'],
    noarchive=False,
)

pyz = PYZ(a.pure)

exe = EXE(
    pyz,
    a.scripts,
    [],
    exclude_binaries=True,
    name='VoteDin',
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    upx=True,
    console=False,
)

coll = COLLECT(
    exe,
    a.binaries,
    a.datas,
    strip=False,
    upx=True,
    upx_exclude=[],
    name='VoteDin',
)
