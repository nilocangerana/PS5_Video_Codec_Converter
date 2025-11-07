import os
import shutil

def get_ffmpeg_path():
    # Path to local ffmpeg binary
    local_path = os.path.join(os.path.dirname(__file__), "bin", "ffmpeg.exe")

    # If local binary exists, use it
    if os.path.exists(local_path):
        return local_path

    # Otherwise, fallback to system ffmpeg (if available)
    ffmpeg_in_path = shutil.which("ffmpeg")
    if ffmpeg_in_path:
        return ffmpeg_in_path

    return None

def get_ffprobe_path():
    # Path to local ffmpeg binary
    local_path = os.path.join(os.path.dirname(__file__), "bin", "ffprobe.exe")

    # If local binary exists, use it
    if os.path.exists(local_path):
        return local_path

    # Otherwise, fallback to system ffmpeg (if available)
    ffprobe_in_path = shutil.which("ffprobe")
    if ffprobe_in_path:
        return ffprobe_in_path

    return None