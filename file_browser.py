import os
from PyQt5.QtCore import QObject, pyqtSignal, QDir, QFileInfo
from PyQt5.QtWidgets import QTreeView, QFileSystemModel, QWidget, QVBoxLayout, QHBoxLayout, QPushButton, QLineEdit, QLabel, QFileDialog
from utils import is_video_file, search_video_files


class FileBrowser(QObject):
    file_selected = pyqtSignal(str)
    directory_selected = pyqtSignal(str)
    
    def __init__(self):
        super().__init__()
        self.current_directory = None
        self.video_files = []
    
    def select_file(self, filepath):
        if os.path.isfile(filepath):
            self.file_selected.emit(filepath)
    
    def select_directory(self, directory):
        if os.path.isdir(directory):
            self.current_directory = directory
            self.directory_selected.emit(directory)
    
    def search_videos(self, directory, recursive=True):
        self.video_files = search_video_files(directory, recursive)
        return self.video_files


class FileBrowserWidget(QWidget):
    file_selected = pyqtSignal(str)
    directory_selected = pyqtSignal(str)
    videos_found = pyqtSignal(list)
    
    def __init__(self, parent=None):
        super().__init__(parent)
        self.browser = FileBrowser()
        self.setup_ui()
        self.connect_signals()
    
    def setup_ui(self):
        layout = QVBoxLayout()
        
        path_layout = QHBoxLayout()
        
        self.path_label = QLabel('当前路径:')
        path_layout.addWidget(self.path_label)
        
        self.path_edit = QLineEdit()
        self.path_edit.setReadOnly(True)
        path_layout.addWidget(self.path_edit)
        
        self.browse_button = QPushButton('浏览...')
        self.browse_button.clicked.connect(self.browse_directory)
        path_layout.addWidget(self.browse_button)
        
        layout.addLayout(path_layout)
        
        search_layout = QHBoxLayout()
        
        self.search_label = QLabel('搜索视频:')
        search_layout.addWidget(self.search_label)
        
        self.search_button = QPushButton('搜索当前目录')
        self.search_button.clicked.connect(lambda: self.search_videos(False))
        search_layout.addWidget(self.search_button)
        
        self.search_recursive_button = QPushButton('搜索子目录')
        self.search_recursive_button.clicked.connect(lambda: self.search_videos(True))
        search_layout.addWidget(self.search_recursive_button)
        
        layout.addLayout(search_layout)
        
        self.file_model = QFileSystemModel()
        self.file_model.setRootPath(QDir.rootPath())
        
        self.file_tree = QTreeView()
        self.file_tree.setModel(self.file_model)
        self.file_tree.setColumnHidden(1, True)
        self.file_tree.setColumnHidden(2, True)
        self.file_tree.setColumnHidden(3, True)
        self.file_tree.setHeaderHidden(True)
        
        for i in range(1, 4):
            self.file_tree.setColumnHidden(i, True)
        
        self.file_tree.clicked.connect(self._on_file_clicked)
        self.file_tree.doubleClicked.connect(self._on_file_double_clicked)
        
        layout.addWidget(self.file_tree)
        
        self.info_label = QLabel('请选择目录或文件')
        layout.addWidget(self.info_label)
        
        self.setLayout(layout)
    
    def connect_signals(self):
        self.browser.file_selected.connect(self.file_selected)
        self.browser.directory_selected.connect(self.directory_selected)
    
    def browse_directory(self):
        directory = QFileDialog.getExistingDirectory(
            self, 
            '选择目录',
            self.current_path() if self.current_path() else QDir.homePath()
        )
        
        if directory:
            self.set_directory(directory)
    
    def set_directory(self, directory):
        if os.path.isdir(directory):
            index = self.file_model.setRootPath(directory)
            self.file_tree.setRootIndex(index)
            self.path_edit.setText(directory)
            self.info_label.setText(f'已选择目录: {directory}')
            self.browser.select_directory(directory)
    
    def current_path(self):
        return self.path_edit.text()
    
    def _on_file_clicked(self, index):
        filepath = self.file_model.filePath(index)
        fileinfo = QFileInfo(filepath)
        
        if fileinfo.isDir():
            self.info_label.setText(f'目录: {fileinfo.fileName()}')
        elif fileinfo.isFile():
            if is_video_file(filepath):
                self.info_label.setText(f'视频文件: {fileinfo.fileName()}')
            else:
                self.info_label.setText(f'文件: {fileinfo.fileName()}')
    
    def _on_file_double_clicked(self, index):
        filepath = self.file_model.filePath(index)
        fileinfo = QFileInfo(filepath)
        
        if fileinfo.isDir():
            self.set_directory(filepath)
        elif fileinfo.isFile() and is_video_file(filepath):
            self.browser.select_file(filepath)
            self.info_label.setText(f'播放: {fileinfo.fileName()}')
    
    def search_videos(self, recursive=True):
        directory = self.current_path()
        if not directory or not os.path.isdir(directory):
            self.info_label.setText('请先选择一个目录')
            return
        
        videos = self.browser.search_videos(directory, recursive)
        self.videos_found.emit(videos)
        self.info_label.setText(f'找到 {len(videos)} 个视频文件')
    
    def get_selected_file(self):
        index = self.file_tree.currentIndex()
        if index.isValid():
            return self.file_model.filePath(index)
        return None
    
    def get_current_directory(self):
        return self.current_path()
