# -*- mode: python ; coding: utf-8 -*-

from PyInstaller.utils.hooks import collect_all

# OpenCV
cv2_datas, cv2_binaries, cv2_hiddenimports = collect_all('cv2')

# MediaPipe
mp_datas, mp_binaries, mp_hiddenimports = collect_all('mediapipe')

# FFmpeg
ffmpeg_datas, ffmpeg_binaries, ffmpeg_hiddenimports = collect_all('imageio_ffmpeg')


a = Analysis(
    ['main.py'],
    pathex=[],

    binaries=[
        ('fluidsynth-v2.6.4-win10-x64-cpp11/bin/*.dll', '.'),
    ] + cv2_binaries + mp_binaries + ffmpeg_binaries,

    datas=[
        ('index.html', '.'),
        ('style.css', '.'),
        ('main.js', '.'),
        ('hand_landmarker.task', '.'),
        ('soundfonts', 'soundfonts'),
    ] + cv2_datas + mp_datas + ffmpeg_datas,

    hiddenimports=(
        cv2_hiddenimports
        + mp_hiddenimports
        + ffmpeg_hiddenimports
    ),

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
    [],
    exclude_binaries=True,
    name='GestureSynth',
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    upx=False,
    console=False,
    disable_windowed_traceback=False,
    argv_emulation=False,
    target_arch=None,
    codesign_identity=None,
    entitlements_file=None,
    icon=['GestureSynth.ico'],
)

coll = COLLECT(
    exe,
    a.binaries,
    a.datas,
    strip=False,
    upx=False,
    upx_exclude=[],
    name='GestureSynth',
)
