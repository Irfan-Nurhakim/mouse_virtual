# -*- mode: python ; coding: utf-8 -*-

from PyInstaller.utils.hooks import collect_data_files

# Kumpulkan semua data file dari mediapipe (termasuk .binarypb)
mediapipe_datas = collect_data_files('mediapipe')

a = Analysis(
    ['VirtualMouse.py'],
    pathex=[],
    binaries=[],
    datas=mediapipe_datas + [
        ('cursor_icon.png', '.'),
        ('C:/Users/Asus/AppData/Local/Programs/Python/Python311/Lib/site-packages/mediapipe/modules/hand_landmark/hand_landmark_tracking_cpu.binarypb',
            'mediapipe/modules/hand_landmark')
    ],
    hiddenimports=[],
    hookspath=[],
    hooksconfig={},
    runtime_hooks=[],
    excludes=[],
    noarchive=False,
    optimize=0,
)

pyz = PYZ(a.pure)

exe = EXE(
    pyz,
    a.scripts,
    a.binaries,
    a.datas,
    [],
    name='VirtualMouse',
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    upx=True,
    upx_exclude=[],
    runtime_tmpdir=None,
    console=False,
    disable_windowed_traceback=False,
    argv_emulation=False,
    target_arch=None,
    codesign_identity=None,
    entitlements_file=None,
    icon='mouse_icon.ico',
)
