import os
import subprocess
import json
import shutil
import time
import re
from PyQt6 import QtCore
from utils import get_ffmpeg_path, get_ffprobe_path

class ConversionWorker(QtCore.QThread):
    file_progress = QtCore.pyqtSignal(float)     # emits current percent (0–100)
    progress = QtCore.pyqtSignal(int, str)       # emits (file index, path)
    message = QtCore.pyqtSignal(str)             # emits log messages
    finished = QtCore.pyqtSignal()               # emits when done
    cancelled = QtCore.pyqtSignal()              # emits if user cancels

    def __init__(self, video_data, parent=None):
        super().__init__(parent)
        self.video_data = video_data
        self.cancel_requested = False
        self.current_process = None  # reference to FFmpeg process

    def request_cancel(self):
        self.cancel_requested = True
        if self.current_process and self.current_process.poll() is None:
            try:
                self.current_process.terminate()
                self.message.emit("⏹️ Terminating current FFmpeg process...")
            except Exception as e:
                self.message.emit(f"⚠️ Error while terminating FFmpeg: {e}")

    def get_video_duration(self, path):
        """Get video duration in seconds using ffprobe."""
        ffprobe_path = get_ffprobe_path()
        if not ffprobe_path:
            self.message.emit("❌ FFprobe not found. Please include ffprobe.exe in the 'bin' folder.")
            return 0.0, ffprobe_path
        
        try:
            startupinfo=self.define_start_info()

            result = subprocess.run(
                [ffprobe_path, "-v", "error", "-show_entries", "format=duration", "-of", "json", path],
                capture_output=True, text=True, startupinfo=startupinfo
            )
            info = json.loads(result.stdout)
            return float(info["format"]["duration"]), ffprobe_path
        except Exception:
            return 0.0, ffprobe_path
        
    def extract_subtitles(self, input_path, ffmpeg_path, ffprobe_path):
        """Extract the default or first English subtitle as .srt next to the video."""
        base, _ = os.path.splitext(input_path)
        srt_path = base + "_ps5.srt"

        try:
            # Probe with JSON
            startupinfo=self.define_start_info()

            probe = subprocess.run(
                [ffprobe_path, "-v", "error", "-print_format", "json", "-show_streams", input_path],
                capture_output=True, text=True, startupinfo=startupinfo
            )
            info = json.loads(probe.stdout)
            streams = info.get("streams", [])

            # Find default or English subtitle
            index = None
            for stream in streams:
                if stream.get("codec_type") != "subtitle":
                    continue
                tags = stream.get("tags", {})
                if tags.get("default") == "1":
                    index = stream["index"]
                    break

            if index is None:
                for stream in streams:
                    if stream.get("codec_type") != "subtitle":
                        continue
                    tags = stream.get("tags", {})
                    if tags.get("language") == "eng":
                        index = stream["index"]
                        break

            if index is None:
                # fallback to first subtitle
                for stream in streams:
                    if stream.get("codec_type") == "subtitle":
                        index = stream["index"]
                        break

            if index is None:
                self.message.emit("⚠️ No subtitle streams found.")
                return False

            # Extract subtitle with conversion
            result = subprocess.run(
                [ffmpeg_path, "-y", "-i", input_path, "-map", f"0:{index}", "-c:s", "srt", srt_path],
                capture_output=True, text=True, startupinfo=startupinfo
            )

            if result.returncode == 0 and os.path.exists(srt_path):
                self.message.emit(f"📝 Extracted subtitle stream #{index} → {os.path.basename(srt_path)}")
                return True
            else:
                self.message.emit("⚠️ Subtitle extraction failed.")
                return False

        except Exception as e:
            self.message.emit(f"⚠️ Subtitle extraction error: {e}")
            return False

    def run(self):
        self.cancel_requested = False

        for i, (path, data) in enumerate(self.video_data.items(), start=1):
            if self.cancel_requested:
                self.message.emit("❌ Conversion cancelled.")
                self.cancelled.emit()
                return

            compatible = data.get("compatible", False)
            if compatible:
                self.message.emit(f"Skipping {path} (already compatible)")
                continue

            self.message.emit(f"Starting conversion: {path}")
            self.progress.emit(i, path)

            # Output path
            base, _ = os.path.splitext(path)
            output_path = base + "_ps5.mp4"

            ffmpeg_path = get_ffmpeg_path()
            if not ffmpeg_path:
                self.message.emit("❌ FFmpeg not found. Please include ffmpeg.exe in the 'bin' folder.")
                self.cancelled.emit()
                return

            # FFmpeg command
            command = [
                ffmpeg_path,
                "-y",  # overwrite output if exists
                "-i", path, # input file
                #video
                "-c:v", "libx264", # use H.264 codec
                "-preset", "medium", # balance between speed and quality
                "-crf", "20",  #Constant Rate Factor lower = higher quality (18–23 typical) default 23, -> lower value, higher quality, Controls the target quality level on a scale of 0–51.
                "-pix_fmt", "yuv420p",      # required for PS5
                #audio
                "-c:a", "aac", # use AAC codec
                "-b:a", "192k", # audio bitrate
                "-movflags", "+faststart",  # helps streaming/playback start faster, rearranges MP4 metadata for smoother playback.
                output_path
            ]

            try:
                startupinfo = self.define_start_info()

                self.current_process = subprocess.Popen(
                    command,
                    stdout=subprocess.PIPE,
                    stderr=subprocess.STDOUT,
                    text=True,
                    bufsize=1,
                    encoding="utf-8",
                    errors="replace",
                    startupinfo=startupinfo
                )

                total_secs, ffprobe_path = self.get_video_duration(path)

                for line in self.current_process.stdout:
                    if self.cancel_requested:
                        self.message.emit("⏹️ Conversion stopped by user.")
                        self.cancelled.emit()
                        return

                    current_line = line.strip()
                    current_line_time = re.search(r"time=(\d+):(\d+):(\d+\.\d+)", current_line)
                    if current_line_time:
                        hours = int(current_line_time.group(1))
                        mins  = int(current_line_time.group(2))
                        secs  = float(current_line_time.group(3))
                        elapsed = hours*3600 + mins*60 + secs
                        if total_secs > 0:
                            percent = elapsed / total_secs * 100
                            if percent > 100:
                                percent = 100
                            self.file_progress.emit(percent)

                # Wait for process to fully exit
                self.file_progress.emit(100.0)
                self.current_process.wait()
                retcode = self.current_process.returncode
                self.current_process = None

                if self.cancel_requested:
                    self.message.emit("❌ Conversion cancelled.")
                    self.cancelled.emit()
                    return
                
                if retcode == 0:
                    self.message.emit(f"✅ Conversion complete: {output_path}")
                    self.extract_subtitles(path, ffmpeg_path, ffprobe_path)
                else:
                    self.message.emit(f"⚠️ FFmpeg failed on {path} (code {retcode})")

            except Exception as e:
                self.message.emit(f"⚠️ Failed to start FFmpeg. Exception: {e}")

        self.finished.emit()


    def define_start_info(self):
        startupinfo = None
        if os.name == "nt":  # Windows only
            startupinfo = subprocess.STARTUPINFO()
            startupinfo.dwFlags |= subprocess.STARTF_USESHOWWINDOW
        return startupinfo