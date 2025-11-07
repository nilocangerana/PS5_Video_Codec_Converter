import os
import shutil
import sys

def get_ffmpeg_path():
    if getattr(sys, 'frozen', False):
        base_path = sys._MEIPASS
    else:
        base_path = os.path.dirname(__file__)

    # Path to local ffmpeg binary
    local_path = os.path.join(base_path, "bin", "ffmpeg.exe")

    # If local binary exists, use it
    if os.path.exists(local_path):
        return local_path

    # Otherwise, fallback to system ffmpeg (if available)
    ffmpeg_in_path = shutil.which("ffmpeg")
    if ffmpeg_in_path:
        return ffmpeg_in_path

    return None

def get_ffprobe_path():
    if getattr(sys, 'frozen', False):
        base_path = sys._MEIPASS
    else:
        base_path = os.path.dirname(__file__)
        
    # Path to local ffmpeg binary
    local_path = os.path.join(base_path, "bin", "ffprobe.exe")

    # If local binary exists, use it
    if os.path.exists(local_path):
        return local_path

    # Otherwise, fallback to system ffmpeg (if available)
    ffprobe_in_path = shutil.which("ffprobe")
    if ffprobe_in_path:
        return ffprobe_in_path

    return None