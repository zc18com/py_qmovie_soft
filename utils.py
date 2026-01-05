import os
import re
from pathlib import Path


def is_video_file(filepath):
    video_extensions = {'.mp4', '.mkv', '.rmvb', '.avi', '.mov', '.flv', '.wmv', '.webm', '.m4v', '.mpg', '.mpeg', '.3gp'}
    return Path(filepath).suffix.lower() in video_extensions


def is_subtitle_file(filepath):
    subtitle_extensions = {'.srt', '.ass', '.ssa', '.sub', '.vtt'}
    return Path(filepath).suffix.lower() in subtitle_extensions


def format_file_size(size_bytes):
    if size_bytes == 0:
        return '0 B'
    size_name = ['B', 'KB', 'MB', 'GB', 'TB']
    i = 0
    while size_bytes >= 1024 and i < len(size_name) - 1:
        size_bytes /= 1024.0
        i += 1
    return f'{size_bytes:.2f} {size_name[i]}'


def format_duration(seconds):
    if seconds is None:
        return '00:00:00'
    hours = int(seconds // 3600)
    minutes = int((seconds % 3600) // 60)
    secs = int(seconds % 60)
    return f'{hours:02d}:{minutes:02d}:{secs:02d}'


def find_subtitle_files(video_path):
    video_dir = os.path.dirname(video_path)
    video_name = os.path.splitext(os.path.basename(video_path))[0]
    
    subtitle_files = []
    
    if os.path.exists(video_dir):
        for filename in os.listdir(video_dir):
            filepath = os.path.join(video_dir, filename)
            if is_subtitle_file(filepath):
                subtitle_name = os.path.splitext(filename)[0]
                if subtitle_name == video_name:
                    subtitle_files.insert(0, filepath)
                else:
                    subtitle_files.append(filepath)
    
    return subtitle_files


def get_video_info(filepath):
    info = {
        'filename': os.path.basename(filepath),
        'filepath': filepath,
        'size': 0,
        'size_formatted': '0 B',
        'duration': 0,
        'duration_formatted': '00:00:00'
    }
    
    try:
        if os.path.exists(filepath):
            info['size'] = os.path.getsize(filepath)
            info['size_formatted'] = format_file_size(info['size'])
    except Exception as e:
        print(f"Error getting video info: {e}")
    
    return info


def search_video_files(directory, recursive=True):
    video_files = []
    
    if not os.path.exists(directory):
        return video_files
    
    if recursive:
        for root, dirs, files in os.walk(directory):
            for filename in files:
                filepath = os.path.join(root, filename)
                if is_video_file(filepath):
                    video_files.append(filepath)
    else:
        for filename in os.listdir(directory):
            filepath = os.path.join(directory, filename)
            if os.path.isfile(filepath) and is_video_file(filepath):
                video_files.append(filepath)
    
    return sorted(video_files)


def get_relative_path(filepath, base_path):
    try:
        return os.path.relpath(filepath, base_path)
    except ValueError:
        return filepath


def sanitize_filename(filename):
    invalid_chars = '<>:"/\\|?*'
    for char in invalid_chars:
        filename = filename.replace(char, '_')
    return filename


def ensure_directory_exists(directory):
    if not os.path.exists(directory):
        os.makedirs(directory)
    return directory
