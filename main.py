import sys
from PyQt6.QtWidgets import QApplication
from gui.main_window import CodeRunnerWindow

def main():
    """启动应用事件循环。"""
    app = QApplication(sys.argv)

    # 统一各平台的控件样式。
    app.setStyle("Fusion")

    window = CodeRunnerWindow()
    window.show()

    sys.exit(app.exec())


if __name__ == "__main__":
    main()
