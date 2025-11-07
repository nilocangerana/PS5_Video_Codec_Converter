import sys
import os
import subprocess
from PyQt6 import QtWidgets, QtCore, QtGui
from video_converter_ui import Ui_Form
from processing_dialog import ConversionDialog
from conversion_worker import ConversionWorker
from utils import get_ffprobe_path

class MainWindow(QtWidgets.QWidget, Ui_Form):
    def __init__(self):
        super().__init__()
        self.setupUi(self)

        # Connect buttons
        self.selectVideoButton.clicked.connect(self.select_files)
        self.convertButton.clicked.connect(self.convert_videos)

        #Table
        self.tableVideoFiles.setColumnCount(3)
        self.tableVideoFiles.setHorizontalHeaderLabels(["File Path", "Codec", "PS5 Compatible"])
        self.tableVideoFiles.setEditTriggers(QtWidgets.QAbstractItemView.EditTrigger.NoEditTriggers)
        self.tableVideoFiles.setSelectionBehavior(QtWidgets.QAbstractItemView.SelectionBehavior.SelectRows)
        header = self.tableVideoFiles.horizontalHeader()
        header.setSectionResizeMode(0, QtWidgets.QHeaderView.ResizeMode.Stretch)    # "File Path" expands
        header.setSectionResizeMode(1, QtWidgets.QHeaderView.ResizeMode.Fixed)  # "Codec"
        header.setSectionResizeMode(2, QtWidgets.QHeaderView.ResizeMode.Fixed)  # "PS5 Compatible"
        self.tableVideoFiles.setColumnWidth(1, 100)
        self.tableVideoFiles.setColumnWidth(2, 100)

        #TextLog
        self.textLog.setReadOnly(True)

        #Data
        self.video_data = {}

    def select_files(self):
        files, _ = QtWidgets.QFileDialog.getOpenFileNames(
            self,
            "Select Video Files",
            "",
            "Video Files (*.mkv *.mp4 *.avi *.mov *.flv)"
        )

        if not files:
            return
        
        self.video_data.clear()
        self.tableVideoFiles.clearContents()
        self.tableVideoFiles.setRowCount(0)
        
        video_quantity=len(files)
        self.tableVideoFiles.setRowCount(video_quantity)

        for i, file in enumerate(files, start=1):
            codec = self.get_video_codec(file)
            compatible = self.is_ps5_compatible(codec)

            self.video_data[file] = {
                "compatible": compatible
            }

            # Populate table
            self.tableVideoFiles.setItem(i-1, 0, QtWidgets.QTableWidgetItem(file))

            codec_item = QtWidgets.QTableWidgetItem(codec)
            codec_item.setTextAlignment(QtCore.Qt.AlignmentFlag.AlignCenter)
            self.tableVideoFiles.setItem(i-1, 1, codec_item)

            if compatible:
                icon = self.style().standardIcon(QtWidgets.QStyle.StandardPixmap.SP_DialogApplyButton)
                label = self.make_icon_label(icon, "PS5 Compatible")
                label.setStyleSheet("background-color: #e3fae9;")
            else:
                icon = self.style().standardIcon(QtWidgets.QStyle.StandardPixmap.SP_DialogCancelButton)
                label = self.make_icon_label(icon, "Not compatible")
                label.setStyleSheet("background-color: #fae3e3;")

            self.tableVideoFiles.setCellWidget(i-1, 2, label)
        
        if video_quantity>1:
            self.textLog.append(f"Loaded {video_quantity} videos.")
        else:
            self.textLog.append(f"Loaded {video_quantity} video.")

    def convert_videos(self):
        if not self.video_data:
            self.textLog.append("No videos selected.")
            return
        
        self.selectVideoButton.setEnabled(False)
        self.convertButton.setEnabled(False)
        self.textLog.append("Start conversion...")

        total = len(self.video_data)
        self.dialog = ConversionDialog(total, self)
        self.dialog.show()

        self.worker = ConversionWorker(self.video_data)
        self.worker.progress.connect(lambda i, p: self.dialog.start_current_processing(p, i))
        self.worker.message.connect(self.textLog.append)
        self.worker.file_progress.connect(lambda percent: self.dialog.progressBar.setValue(int(percent)))
        self.worker.finished.connect(self.on_conversion_finished)
        self.worker.cancelled.connect(self.on_conversion_cancelled)
        #self.worker.cancelled.connect(self.dialog.close)

        self.dialog.cancelButton.clicked.connect(self.worker.request_cancel)
        self.dialog.rejected.connect(self.worker.request_cancel)

        self.worker.start()

    def cancel_conversion(self):
        self.cancel_requested = True

    def get_video_codec(self, file_path: str) -> str:
        """Extract video codec using ffprobe."""
        ffprobe_path = get_ffprobe_path()
        if not ffprobe_path:
            self.textLog.append("❌ FFprobe not found. Please include ffprobe.exe in the 'bin' folder.")
            return "Unknown"
        
        try:
            result = subprocess.run(
                [
                    "ffprobe",
                    "-v", "error",
                    "-select_streams", "v:0",
                    "-show_entries", "stream=codec_name",
                    "-of", "default=nokey=1:noprint_wrappers=1",
                    file_path,
                ],
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
                text=True,
            )
            return result.stdout.strip() or "Unknown"
        except Exception:
            return "Unknown"
    
    def is_ps5_compatible(self, codec: str) -> bool:
        """Check basic PS5 video codec compatibility."""
        compatible_codecs = {"h264"}
        return codec.lower() in compatible_codecs
    
    def make_icon_label(self, icon: QtGui.QIcon, tooltip: str = None, size: int = 16):
        label = QtWidgets.QLabel()
        label.setAlignment(QtCore.Qt.AlignmentFlag.AlignCenter)
        pixmap = icon.pixmap(size, size)
        label.setPixmap(pixmap)
        if tooltip:
            label.setToolTip(tooltip)
        return label
    
    def on_conversion_finished(self):
        self.textLog.append("✅ All conversions finished.")
        self.dialog.work_finished = True
        self.dialog.close()
        self.selectVideoButton.setEnabled(True)
        self.convertButton.setEnabled(True)

    def on_conversion_cancelled(self):
        self.textLog.append("❌ Conversion cancelled.")
        self.dialog.close()
        self.selectVideoButton.setEnabled(True)
        self.convertButton.setEnabled(True)

if __name__ == "__main__":
    app = QtWidgets.QApplication(sys.argv)
    window = MainWindow()
    window.show()
    sys.exit(app.exec())