import sys
from pathlib import Path
from PySide6.QtWidgets import QApplication
from ui.main_window import MainWindow


def main():
    app = QApplication(sys.argv)
    app.setApplicationName("StepViewer")

    window = MainWindow()
    if len(sys.argv) > 1:
        folder = Path(sys.argv[1]).expanduser()
        if folder.is_dir():
            window.current_folder = folder
            window.load_folder()
    window.show()

    sys.exit(app.exec())


if __name__ == "__main__":
    main()
