import os
import re
import chardet
from PyQt5.QtCore import QObject, pyqtSignal, QTimer
from PyQt5.QtGui import QFont
import pysrt


class SubtitleItem:
    def __init__(self, start_time, end_time, text):
        self.start_time = start_time
        self.end_time = end_time
        self.text = text


class SubtitleParser:
    @staticmethod
    def detect_encoding(filepath):
        with open(filepath, 'rb') as f:
            raw_data = f.read(10000)
            result = chardet.detect(raw_data)
            return result['encoding'] or 'utf-8'
    
    @staticmethod
    def parse_srt(filepath):
        try:
            encoding = SubtitleParser.detect_encoding(filepath)
            subs = pysrt.open(filepath, encoding=encoding)
            subtitles = []
            
            for sub in subs:
                start_time = sub.start.ordinal / 1000.0
                end_time = sub.end.ordinal / 1000.0
                text = sub.text.replace('\n', ' ')
                subtitles.append(SubtitleItem(start_time, end_time, text))
            
            return subtitles
        except Exception as e:
            print(f"Error parsing SRT file: {e}")
            return []
    
    @staticmethod
    def parse_ass(filepath):
        subtitles = []
        try:
            encoding = SubtitleParser.detect_encoding(filepath)
            with open(filepath, 'r', encoding=encoding) as f:
                lines = f.readlines()
            
            for line in lines:
                if line.startswith('Dialogue:'):
                    parts = line.split(',', 9)
                    if len(parts) >= 10:
                        start_time = SubtitleParser._parse_ass_time(parts[1].strip())
                        end_time = SubtitleParser._parse_ass_time(parts[2].strip())
                        text = parts[9].strip()
                        text = re.sub(r'\{[^}]+\}', '', text)
                        text = text.replace('\\N', ' ').replace('\\n', ' ')
                        subtitles.append(SubtitleItem(start_time, end_time, text))
        except Exception as e:
            print(f"Error parsing ASS file: {e}")
        
        return subtitles
    
    @staticmethod
    def _parse_ass_time(time_str):
        h, m, s = time_str.split(':')
        s, ms = s.split('.')
        return int(h) * 3600 + int(m) * 60 + int(s) + int(ms) / 100.0
    
    @staticmethod
    def parse_vtt(filepath):
        subtitles = []
        try:
            encoding = SubtitleParser.detect_encoding(filepath)
            with open(filepath, 'r', encoding=encoding) as f:
                content = f.read()
            
            pattern = r'(\d{2}:\d{2}:\d{2}\.\d{3}) --> (\d{2}:\d{2}:\d{2}\.\d{3})\n([\s\S]*?)(?=\n\n|\Z)'
            matches = re.findall(pattern, content)
            
            for match in matches:
                start_time = SubtitleParser._parse_vtt_time(match[0])
                end_time = SubtitleParser._parse_vtt_time(match[1])
                text = match[2].strip().replace('\n', ' ')
                subtitles.append(SubtitleItem(start_time, end_time, text))
        except Exception as e:
            print(f"Error parsing VTT file: {e}")
        
        return subtitles
    
    @staticmethod
    def _parse_vtt_time(time_str):
        h, m, s = time_str.split(':')
        s, ms = s.split('.')
        return int(h) * 3600 + int(m) * 60 + int(s) + int(ms) / 1000.0
    
    @staticmethod
    def parse_subtitle(filepath):
        ext = os.path.splitext(filepath)[1].lower()
        
        if ext == '.srt':
            return SubtitleParser.parse_srt(filepath)
        elif ext in ['.ass', '.ssa']:
            return SubtitleParser.parse_ass(filepath)
        elif ext == '.vtt':
            return SubtitleParser.parse_vtt(filepath)
        else:
            return []


class SubtitleManager(QObject):
    subtitle_loaded = pyqtSignal(list)
    current_subtitle = pyqtSignal(str)
    subtitle_cleared = pyqtSignal()
    
    def __init__(self):
        super().__init__()
        self.subtitles = []
        self.current_index = -1
        self.subtitle_offset = 0
        self.subtitle_enabled = True
        self.subtitle_font = QFont('Arial', 20)
        self.subtitle_color = '#FFFFFF'
    
    def load_subtitle(self, filepath):
        self.subtitles = SubtitleParser.parse_subtitle(filepath)
        if self.subtitles:
            self.subtitle_loaded.emit(self.subtitles)
            return True
        return False
    
    def clear_subtitle(self):
        self.subtitles = []
        self.current_index = -1
        self.subtitle_cleared.emit()
    
    def update_subtitle(self, current_time):
        if not self.subtitles or not self.subtitle_enabled:
            self.current_index = -1
            self.subtitle_cleared.emit()
            return
        
        adjusted_time = current_time + self.subtitle_offset
        
        new_index = -1
        for i, sub in enumerate(self.subtitles):
            if sub.start_time <= adjusted_time <= sub.end_time:
                new_index = i
                break
        
        if new_index != self.current_index:
            self.current_index = new_index
            if new_index >= 0:
                self.current_subtitle.emit(self.subtitles[new_index].text)
            else:
                self.subtitle_cleared.emit()
    
    def set_subtitle_offset(self, offset):
        self.subtitle_offset = offset
    
    def set_subtitle_enabled(self, enabled):
        self.subtitle_enabled = enabled
        if not enabled:
            self.subtitle_cleared.emit()
    
    def set_subtitle_font(self, font):
        self.subtitle_font = font
    
    def set_subtitle_color(self, color):
        self.subtitle_color = color
    
    def get_subtitle_count(self):
        return len(self.subtitles)
    
    def has_subtitle(self):
        return len(self.subtitles) > 0
