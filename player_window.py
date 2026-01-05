import os
import sys
from PyQt5.QtWidgets import (QMainWindow, QWidget, QVBoxLayout, QHBoxLayout, 
                             QPushButton, QSlider, QLabel, QFileDialog, 
                             QSplitter, QAction, QMenu, QStatusBar, QDockWidget,
                             QStyle, QToolButton, QComboBox, QInputDialog, QMessageBox)
from PyQt5.QtCore import Qt, QTimer, QUrl
from PyQt5.QtGui import QIcon, QFont, QColor
import vlc

from playlist import PlaylistManager, PlaylistWidget
from file_browser import FileBrowserWidget
from subtitle import SubtitleManager
from utils import is_video_file, find_subtitle_files, format_duration


class VideoWidget(QWidget):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setMinimumSize(640, 480)
        self.vlc_instance = None
        self.media_player = None
        self.setStyleSheet('background-color: black;')
    
    def set_vlc_instance(self, vlc_instance, media_player):
        self.vlc_instance = vlc_instance
        self.media_player = media_player
        if sys.platform.startswith('linux'):
            self.media_player.set_xwindow(self.winId())
        elif sys.platform == "win32":
            self.media_player.set_hwnd(self.winId())
        elif sys.platform == "darwin":
            self.media_player.set_nsobject(self.winId())


class PlayerWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.vlc_instance = vlc.Instance()
        self.media_player = self.vlc_instance.media_player_new()
        self.current_media = None
        
        self.playlist_manager = PlaylistManager()
        self.subtitle_manager = SubtitleManager()
        
        self.is_playing = False
        self.is_muted = False
        self.current_volume = 100
        self.playback_rate = 1.0
        
        self.position_timer = QTimer()
        self.position_timer.timeout.connect(self.update_position)
        
        self.setup_ui()
        self.connect_signals()
    
    def setup_ui(self):
        self.setWindowTitle('Python 视频播放器')
        self.setGeometry(100, 100, 1200, 800)
        
        self.create_menu_bar()
        self.create_central_widget()
        self.create_dock_widgets()
        self.create_status_bar()
    
    def create_menu_bar(self):
        menubar = self.menuBar()
        
        file_menu = menubar.addMenu('文件(&F)')
        
        open_file_action = QAction('打开文件(&O)', self)
        open_file_action.setShortcut('Ctrl+O')
        open_file_action.triggered.connect(self.open_file)
        file_menu.addAction(open_file_action)
        
        open_folder_action = QAction('打开文件夹(&D)', self)
        open_folder_action.setShortcut('Ctrl+D')
        open_folder_action.triggered.connect(self.open_folder)
        file_menu.addAction(open_folder_action)
        
        file_menu.addSeparator()
        
        save_playlist_action = QAction('保存播放列表(&S)', self)
        save_playlist_action.setShortcut('Ctrl+S')
        save_playlist_action.triggered.connect(self.save_playlist)
        file_menu.addAction(save_playlist_action)
        
        load_playlist_action = QAction('加载播放列表(&L)', self)
        load_playlist_action.setShortcut('Ctrl+L')
        load_playlist_action.triggered.connect(self.load_playlist)
        file_menu.addAction(load_playlist_action)
        
        file_menu.addSeparator()
        
        exit_action = QAction('退出(&X)', self)
        exit_action.setShortcut('Ctrl+Q')
        exit_action.triggered.connect(self.close)
        file_menu.addAction(exit_action)
        
        playback_menu = menubar.addMenu('播放(&P)')
        
        play_action = QAction('播放(&P)', self)
        play_action.setShortcut('Space')
        play_action.triggered.connect(self.play_pause)
        playback_menu.addAction(play_action)
        
        stop_action = QAction('停止(&S)', self)
        stop_action.setShortcut('Ctrl+S')
        stop_action.triggered.connect(self.stop)
        playback_menu.addAction(stop_action)
        
        previous_action = QAction('上一个(&B)', self)
        previous_action.setShortcut('Ctrl+Left')
        previous_action.triggered.connect(self.previous)
        playback_menu.addAction(previous_action)
        
        next_action = QAction('下一个(&N)', self)
        next_action.setShortcut('Ctrl+Right')
        next_action.triggered.connect(self.next)
        playback_menu.addAction(next_action)
        
        playback_menu.addSeparator()
        
        mute_action = QAction('静音(&M)', self)
        mute_action.setShortcut('M')
        mute_action.triggered.connect(self.toggle_mute)
        playback_menu.addAction(mute_action)
        
        fullscreen_action = QAction('全屏(&F)', self)
        fullscreen_action.setShortcut('F')
        fullscreen_action.triggered.connect(self.toggle_fullscreen)
        playback_menu.addAction(fullscreen_action)
        
        subtitle_menu = menubar.addMenu('字幕(&T)')
        
        load_subtitle_action = QAction('加载字幕(&L)', self)
        load_subtitle_action.triggered.connect(self.load_subtitle)
        subtitle_menu.addAction(load_subtitle_action)
        
        subtitle_menu.addSeparator()
        
        toggle_subtitle_action = QAction('显示/隐藏字幕(&T)', self)
        toggle_subtitle_action.setShortcut('T')
        toggle_subtitle_action.triggered.connect(self.toggle_subtitle)
        subtitle_menu.addAction(toggle_subtitle_action)
        
        subtitle_offset_action = QAction('字幕偏移(&O)', self)
        subtitle_offset_action.triggered.connect(self.adjust_subtitle_offset)
        subtitle_menu.addAction(subtitle_offset_action)
        
        help_menu = menubar.addMenu('帮助(&H)')
        
        about_action = QAction('关于(&A)', self)
        about_action.triggered.connect(self.show_about)
        help_menu.addAction(about_action)
    
    def create_central_widget(self):
        central_widget = QWidget()
        self.setCentralWidget(central_widget)
        
        main_layout = QVBoxLayout()
        
        self.video_widget = VideoWidget()
        self.video_widget.set_vlc_instance(self.vlc_instance, self.media_player)
        
        self.subtitle_label = QLabel()
        self.subtitle_label.setAlignment(Qt.AlignCenter)
        self.subtitle_label.setStyleSheet('color: white; background-color: rgba(0, 0, 0, 128); padding: 10px;')
        self.subtitle_label.setFont(QFont('Arial', 20))
        self.subtitle_label.hide()
        
        video_layout = QVBoxLayout()
        video_layout.addWidget(self.video_widget, stretch=1)
        video_layout.addWidget(self.subtitle_label, alignment=Qt.AlignBottom | Qt.AlignHCenter)
        
        main_layout.addLayout(video_layout)
        
        control_layout = QHBoxLayout()
        
        self.play_button = QPushButton()
        self.play_button.setIcon(self.style().standardIcon(QStyle.SP_MediaPlay))
        self.play_button.clicked.connect(self.play_pause)
        control_layout.addWidget(self.play_button)
        
        self.stop_button = QPushButton()
        self.stop_button.setIcon(self.style().standardIcon(QStyle.SP_MediaStop))
        self.stop_button.clicked.connect(self.stop)
        control_layout.addWidget(self.stop_button)
        
        self.previous_button = QPushButton()
        self.previous_button.setIcon(self.style().standardIcon(QStyle.SP_MediaSkipBackward))
        self.previous_button.clicked.connect(self.previous)
        control_layout.addWidget(self.previous_button)
        
        self.next_button = QPushButton()
        self.next_button.setIcon(self.style().standardIcon(QStyle.SP_MediaSkipForward))
        self.next_button.clicked.connect(self.next)
        control_layout.addWidget(self.next_button)
        
        control_layout.addSpacing(20)
        
        self.position_slider = QSlider(Qt.Horizontal)
        self.position_slider.setRange(0, 1000)
        self.position_slider.sliderMoved.connect(self.set_position)
        self.position_slider.sliderPressed.connect(self.slider_pressed)
        self.position_slider.sliderReleased.connect(self.slider_released)
        control_layout.addWidget(self.position_slider)
        
        control_layout.addSpacing(20)
        
        self.time_label = QLabel('00:00:00 / 00:00:00')
        control_layout.addWidget(self.time_label)
        
        control_layout.addSpacing(20)
        
        self.volume_slider = QSlider(Qt.Horizontal)
        self.volume_slider.setRange(0, 100)
        self.volume_slider.setValue(100)
        self.volume_slider.setFixedWidth(100)
        self.volume_slider.valueChanged.connect(self.set_volume)
        control_layout.addWidget(self.volume_slider)
        
        self.volume_label = QLabel('100%')
        control_layout.addWidget(self.volume_label)
        
        self.mute_button = QPushButton()
        self.mute_button.setIcon(self.style().standardIcon(QStyle.SP_MediaVolume))
        self.mute_button.clicked.connect(self.toggle_mute)
        control_layout.addWidget(self.mute_button)
        
        control_layout.addSpacing(20)
        
        self.fullscreen_button = QPushButton()
        self.fullscreen_button.setIcon(self.style().standardIcon(QStyle.SP_TitleBarMaxButton))
        self.fullscreen_button.clicked.connect(self.toggle_fullscreen)
        control_layout.addWidget(self.fullscreen_button)
        
        main_layout.addLayout(control_layout)
        
        central_widget.setLayout(main_layout)
    
    def create_dock_widgets(self):
        splitter = QSplitter(Qt.Horizontal)
        
        self.file_browser_widget = FileBrowserWidget()
        file_browser_dock = QDockWidget('文件浏览器', self)
        file_browser_dock.setWidget(self.file_browser_widget)
        file_browser_dock.setFeatures(QDockWidget.DockWidgetFloatable | QDockWidget.DockWidgetMovable)
        self.addDockWidget(Qt.LeftDockWidgetArea, file_browser_dock)
        
        self.playlist_widget = PlaylistWidget()
        playlist_dock = QDockWidget('播放列表', self)
        playlist_dock.setWidget(self.playlist_widget)
        playlist_dock.setFeatures(QDockWidget.DockWidgetFloatable | QDockWidget.DockWidgetMovable)
        self.addDockWidget(Qt.RightDockWidgetArea, playlist_dock)
    
    def create_status_bar(self):
        self.status_bar = QStatusBar()
        self.setStatusBar(self.status_bar)
        self.status_bar.showMessage('就绪')
    
    def connect_signals(self):
        self.file_browser_widget.file_selected.connect(self.play_file)
        self.file_browser_widget.videos_found.connect(self.add_videos_to_playlist)
        
        self.playlist_widget.item_double_clicked.connect(self.play_playlist_item)
        
        self.playlist_manager.playlist_changed.connect(self.update_playlist_display)
        self.playlist_manager.current_item_changed.connect(self.on_playlist_item_changed)
        
        self.subtitle_manager.current_subtitle.connect(self.show_subtitle)
        self.subtitle_manager.subtitle_cleared.connect(self.hide_subtitle)
    
    def open_file(self):
        filepath, _ = QFileDialog.getOpenFileName(
            self, 
            '打开视频文件',
            '',
            '视频文件 (*.mp4 *.mkv *.rmvb *.avi *.mov *.flv *.wmv *.webm *.m4v *.mpg *.mpeg *.3gp);;所有文件 (*.*)'
        )
        
        if filepath:
            self.play_file(filepath)
    
    def open_folder(self):
        directory = QFileDialog.getExistingDirectory(self, '打开文件夹')
        if directory:
            self.file_browser_widget.set_directory(directory)
    
    def play_file(self, filepath):
        if is_video_file(filepath):
            self.playlist_manager.add_item(filepath)
            index = self.playlist_manager.get_count() - 1
            self.playlist_manager.set_current_index(index)
            self.load_media(filepath)
            self.play()
            
            subtitle_files = find_subtitle_files(filepath)
            if subtitle_files:
                self.subtitle_manager.load_subtitle(subtitle_files[0])
                self.status_bar.showMessage(f'已加载字幕: {os.path.basename(subtitle_files[0])}')
    
    def load_media(self, filepath):
        self.current_media = self.vlc_instance.media_new(filepath)
        self.media_player.set_media(self.current_media)
        self.media_player.play()
        self.media_player.pause()
        self.update_time_label()
    
    def play(self):
        if self.current_media:
            self.media_player.play()
            self.is_playing = True
            self.play_button.setIcon(self.style().standardIcon(QStyle.SP_MediaPause))
            self.position_timer.start(100)
            self.status_bar.showMessage('播放中')
    
    def pause(self):
        self.media_player.pause()
        self.is_playing = False
        self.play_button.setIcon(self.style().standardIcon(QStyle.SP_MediaPlay))
        self.position_timer.stop()
        self.status_bar.showMessage('已暂停')
    
    def play_pause(self):
        if self.is_playing:
            self.pause()
        else:
            self.play()
    
    def stop(self):
        self.media_player.stop()
        self.is_playing = False
        self.play_button.setIcon(self.style().standardIcon(QStyle.SP_MediaPlay))
        self.position_timer.stop()
        self.position_slider.setValue(0)
        self.subtitle_manager.clear_subtitle()
        self.status_bar.showMessage('已停止')
    
    def previous(self):
        if self.playlist_manager.previous():
            item = self.playlist_manager.get_current_item()
            if item:
                self.load_media(item.filepath)
                self.play()
    
    def next(self):
        if self.playlist_manager.next():
            item = self.playlist_manager.get_current_item()
            if item:
                self.load_media(item.filepath)
                self.play()
    
    def set_position(self, position):
        if self.current_media:
            pos = position / 1000.0
            self.media_player.set_position(pos)
    
    def slider_pressed(self):
        self.position_timer.stop()
    
    def slider_released(self):
        if self.is_playing:
            self.position_timer.start(100)
    
    def update_position(self):
        if self.current_media and self.media_player.is_playing():
            position = self.media_player.get_position()
            self.position_slider.setValue(int(position * 1000))
            
            current_time = self.media_player.get_time() / 1000.0
            self.update_time_label()
            
            if self.subtitle_manager.has_subtitle():
                self.subtitle_manager.update_subtitle(current_time)
    
    def update_time_label(self):
        current_time = self.media_player.get_time() / 1000.0
        total_time = self.media_player.get_length() / 1000.0
        
        current_str = format_duration(current_time)
        total_str = format_duration(total_time)
        
        self.time_label.setText(f'{current_str} / {total_str}')
    
    def set_volume(self, volume):
        self.media_player.audio_set_volume(volume)
        self.current_volume = volume
        self.volume_label.setText(f'{volume}%')
        
        if volume == 0:
            self.is_muted = True
            self.mute_button.setIcon(self.style().standardIcon(QStyle.SP_MediaVolumeMuted))
        else:
            self.is_muted = False
            self.mute_button.setIcon(self.style().standardIcon(QStyle.SP_MediaVolume))
    
    def toggle_mute(self):
        if self.is_muted:
            self.volume_slider.setValue(self.current_volume if self.current_volume > 0 else 100)
        else:
            self.volume_slider.setValue(0)
    
    def toggle_fullscreen(self):
        if self.isFullScreen():
            self.showNormal()
        else:
            self.showFullScreen()
    
    def load_subtitle(self):
        filepath, _ = QFileDialog.getOpenFileName(
            self,
            '打开字幕文件',
            '',
            '字幕文件 (*.srt *.ass *.ssa *.sub *.vtt);;所有文件 (*.*)'
        )
        
        if filepath:
            if self.subtitle_manager.load_subtitle(filepath):
                self.status_bar.showMessage(f'已加载字幕: {os.path.basename(filepath)}')
            else:
                QMessageBox.warning(self, '错误', '无法加载字幕文件')
    
    def toggle_subtitle(self):
        self.subtitle_manager.set_subtitle_enabled(not self.subtitle_manager.subtitle_enabled)
        status = '已启用' if self.subtitle_manager.subtitle_enabled else '已禁用'
        self.status_bar.showMessage(f'字幕{status}')
    
    def adjust_subtitle_offset(self):
        offset, ok = QInputDialog.getInt(
            self,
            '字幕偏移',
            '输入偏移量（毫秒）:',
            int(self.subtitle_manager.subtitle_offset * 1000),
            -10000,
            10000
        )
        
        if ok:
            self.subtitle_manager.set_subtitle_offset(offset / 1000.0)
            self.status_bar.showMessage(f'字幕偏移: {offset}ms')
    
    def show_subtitle(self, text):
        self.subtitle_label.setText(text)
        self.subtitle_label.show()
    
    def hide_subtitle(self):
        self.subtitle_label.hide()
    
    def add_videos_to_playlist(self, videos):
        self.playlist_manager.add_items(videos)
        self.status_bar.showMessage(f'已添加 {len(videos)} 个视频到播放列表')
    
    def play_playlist_item(self, index):
        self.playlist_manager.set_current_index(index)
        item = self.playlist_manager.get_current_item()
        if item:
            self.load_media(item.filepath)
            self.play()
    
    def update_playlist_display(self):
        items = self.playlist_manager.items
        current_index = self.playlist_manager.current_index
        self.playlist_widget.update_playlist(items, current_index)
    
    def on_playlist_item_changed(self, index):
        self.playlist_widget.highlight_current_item(index)
    
    def save_playlist(self):
        filepath, _ = QFileDialog.getSaveFileName(
            self,
            '保存播放列表',
            '',
            'M3U 播放列表 (*.m3u);;所有文件 (*.*)'
        )
        
        if filepath:
            if not filepath.endswith('.m3u'):
                filepath += '.m3u'
            
            if self.playlist_manager.save_to_m3u(filepath):
                self.status_bar.showMessage(f'播放列表已保存: {filepath}')
            else:
                QMessageBox.warning(self, '错误', '无法保存播放列表')
    
    def load_playlist(self):
        filepath, _ = QFileDialog.getOpenFileName(
            self,
            '加载播放列表',
            '',
            'M3U 播放列表 (*.m3u);;所有文件 (*.*)'
        )
        
        if filepath:
            if self.playlist_manager.load_from_m3u(filepath):
                self.status_bar.showMessage(f'播放列表已加载: {filepath}')
            else:
                QMessageBox.warning(self, '错误', '无法加载播放列表')
    
    def show_about(self):
        QMessageBox.about(
            self,
            '关于',
            'Python 视频播放器\n\n'
            '基于 PyQt5 和 VLC 开发的跨平台视频播放器\n'
            '支持多种视频格式和字幕文件\n\n'
            '功能特性:\n'
            '- 支持主流视频格式\n'
            '- 播放列表管理\n'
            '- 字幕支持\n'
            '- 文件浏览器\n'
            '- 视频搜索'
        )
    
    def closeEvent(self, event):
        self.stop()
        event.accept()
