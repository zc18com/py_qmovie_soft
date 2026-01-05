import os
from PyQt5.QtCore import QObject, pyqtSignal
from PyQt5.QtWidgets import QListWidget, QListWidgetItem, QMenu, QAction
from PyQt5.QtGui import QIcon
from PyQt5.QtCore import Qt
from utils import is_video_file, get_video_info, sanitize_filename


class PlaylistItem:
    def __init__(self, filepath):
        self.filepath = filepath
        self.info = get_video_info(filepath)
    
    def __str__(self):
        return self.info['filename']


class PlaylistManager(QObject):
    playlist_changed = pyqtSignal()
    current_item_changed = pyqtSignal(int)
    item_added = pyqtSignal(int)
    item_removed = pyqtSignal(int)
    
    def __init__(self):
        super().__init__()
        self.items = []
        self.current_index = -1
    
    def add_item(self, filepath):
        if is_video_file(filepath) and filepath not in [item.filepath for item in self.items]:
            item = PlaylistItem(filepath)
            self.items.append(item)
            self.item_added.emit(len(self.items) - 1)
            self.playlist_changed.emit()
            return len(self.items) - 1
        return -1
    
    def add_items(self, filepaths):
        added_indices = []
        for filepath in filepaths:
            index = self.add_item(filepath)
            if index >= 0:
                added_indices.append(index)
        return added_indices
    
    def remove_item(self, index):
        if 0 <= index < len(self.items):
            del self.items[index]
            if self.current_index >= len(self.items):
                self.current_index = len(self.items) - 1
            elif self.current_index > index:
                self.current_index -= 1
            self.item_removed.emit(index)
            self.playlist_changed.emit()
            return True
        return False
    
    def clear(self):
        self.items = []
        self.current_index = -1
        self.playlist_changed.emit()
    
    def get_item(self, index):
        if 0 <= index < len(self.items):
            return self.items[index]
        return None
    
    def get_current_item(self):
        return self.get_item(self.current_index)
    
    def set_current_index(self, index):
        if 0 <= index < len(self.items):
            self.current_index = index
            self.current_item_changed.emit(index)
            return True
        return False
    
    def next(self):
        if self.current_index < len(self.items) - 1:
            return self.set_current_index(self.current_index + 1)
        return False
    
    def previous(self):
        if self.current_index > 0:
            return self.set_current_index(self.current_index - 1)
        return False
    
    def get_count(self):
        return len(self.items)
    
    def is_empty(self):
        return len(self.items) == 0
    
    def save_to_m3u(self, filepath):
        try:
            with open(filepath, 'w', encoding='utf-8') as f:
                f.write('#EXTM3U\n')
                for item in self.items:
                    f.write(f'#EXTINF:-1,{item.info["filename"]}\n')
                    f.write(f'{item.filepath}\n')
            return True
        except Exception as e:
            print(f"Error saving playlist: {e}")
            return False
    
    def load_from_m3u(self, filepath):
        try:
            self.clear()
            with open(filepath, 'r', encoding='utf-8') as f:
                lines = f.readlines()
            
            for line in lines:
                line = line.strip()
                if line and not line.startswith('#'):
                    if os.path.exists(line):
                        self.add_item(line)
            self.playlist_changed.emit()
            return True
        except Exception as e:
            print(f"Error loading playlist: {e}")
            return False
    
    def get_all_filepaths(self):
        return [item.filepath for item in self.items]


class PlaylistWidget(QListWidget):
    item_double_clicked = pyqtSignal(int)
    
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setSelectionMode(QListWidget.SingleSelection)
        self.setDragDropMode(QListWidget.InternalMove)
        self.itemDoubleClicked.connect(self._on_item_double_clicked)
        self.setContextMenuPolicy(Qt.CustomContextMenu)
        self.customContextMenuRequested.connect(self._show_context_menu)
    
    def _on_item_double_clicked(self, item):
        index = self.row(item)
        self.item_double_clicked.emit(index)
    
    def _show_context_menu(self, position):
        item = self.itemAt(position)
        if item:
            menu = QMenu(self)
            
            remove_action = QAction('移除', self)
            remove_action.triggered.connect(lambda: self._remove_item(item))
            menu.addAction(remove_action)
            
            clear_action = QAction('清空播放列表', self)
            clear_action.triggered.connect(self.clear)
            menu.addAction(clear_action)
            
            menu.exec_(self.mapToGlobal(position))
    
    def _remove_item(self, item):
        index = self.row(item)
        self.takeItem(index)
    
    def update_playlist(self, items, current_index):
        self.clear()
        for i, item in enumerate(items):
            list_item = QListWidgetItem(f"{i + 1}. {item.info['filename']}")
            list_item.setData(Qt.UserRole, item.filepath)
            list_item.setToolTip(f"{item.info['filename']}\n大小: {item.info['size_formatted']}")
            self.addItem(list_item)
        
        if 0 <= current_index < self.count():
            self.setCurrentRow(current_index)
    
    def highlight_current_item(self, index):
        if 0 <= index < self.count():
            self.setCurrentRow(index)
