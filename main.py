import sys
from PyQt5.QtWidgets import QApplication
from PyQt5.QtCore import Qt
from player_window import PlayerWindow


def main():
    QApplication.setAttribute(Qt.AA_EnableHighDpiScaling)
    QApplication.setAttribute(Qt.AA_UseHighDpiPixmaps)
    
    app = QApplication(sys.argv)
    
    app.setApplicationName('Python 视频播放器')
    app.setOrganizationName('VideoPlayer')
    
    player = PlayerWindow()
    player.show()
    
    sys.exit(app.exec_())


if __name__ == '__main__':
    main()
