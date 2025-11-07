import os
from PyQt6 import QtWidgets, QtCore
from processing_dialog_ui import Ui_Dialog


class ConversionDialog(QtWidgets.QDialog, Ui_Dialog):
    def __init__(self, total_files, parent=None):
        super().__init__(parent)
        self.setupUi(self)
        self.setWindowTitle("Converting Videos")
        self.setModal(True)

        self.cancel_requested = False

        self.totalLabel.setText(f"/{total_files}")

        self.cancelButton.clicked.connect(self.request_cancel)

    def request_cancel(self):
        self.cancel_requested = True
        self.cancelButton.setEnabled(False)

    def start_current_processing(self, path, index):
        self.progressBar.setValue(0)
        self.currentIdxLabel.setText(f"{index}")
        self.pathLabel.setText(f"{path}")


    def closeEvent(self, event):
        """When user clicks the X, treat it like a cancel request."""
        # If conversion is already finished or being cancelled, allow close
        if getattr(self, "work_finished", False) or self.cancel_requested:
            event.accept()
        else:
            # Otherwise, treat close like a cancel attempt
            self.request_cancel()
            self.reject()  # triggers the rejected signal