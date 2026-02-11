---
name: video-editor
description: "Edit video programmatically with FFmpeg and MoviePy. Use when trimming, concatenating, or processing video files."
---

# Video Editor Engine

Programmatic video editing with FFmpeg and Python.

## FFmpeg Basics

### Trim Video
```bash
ffmpeg -i input.mp4 -ss 00:01:00 -t 00:00:30 -c copy output.mp4
```

### Concatenate
```bash
# Create file list
echo "file 'clip1.mp4'" > list.txt
echo "file 'clip2.mp4'" >> list.txt

ffmpeg -f concat -safe 0 -i list.txt -c copy output.mp4
```

### Add Audio
```bash
ffmpeg -i video.mp4 -i audio.mp3 -c:v copy -c:a aac -shortest output.mp4
```

### Scale/Resize
```bash
# 1080p
ffmpeg -i input.mp4 -vf scale=1920:1080 output.mp4

# Maintain aspect ratio
ffmpeg -i input.mp4 -vf scale=-1:1080 output.mp4
```

## MoviePy (Python)

### Basic Edit
```python
from moviepy.editor import VideoFileClip, concatenate_videoclips

clip = VideoFileClip("input.mp4")
clip = clip.subclip(0, 30)  # First 30 seconds
clip.write_videofile("output.mp4")
```

### Text Overlay
```python
from moviepy.editor import TextClip, CompositeVideoClip

txt = TextClip("Hello World", fontsize=70, color='white')
txt = txt.set_position('center').set_duration(5)
video = CompositeVideoClip([clip, txt])
```

### Audio Control
```python
from moviepy.editor import AudioFileClip

audio = AudioFileClip("music.mp3")
video = video.set_audio(audio)
```

## Export Settings

| Platform | Resolution | FPS | Codec | Bitrate |
|----------|------------|-----|-------|---------|
| YouTube | 1920x1080 | 60 | H.264 | 8-12 Mbps |
| TikTok | 1080x1920 | 30 | H.264 | 6 Mbps |
| Twitter | 1280x720 | 30 | H.264 | 5 Mbps |

## Workflow

1. Verify all source assets exist
2. Create project directory
3. Execute edits
4. Render to temp location
5. Verify output
6. Move to final destination
