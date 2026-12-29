import os
import re
import yt_dlp
from pydub import AudioSegment
DOWNLOAD_DIR = 'downloades'
os.makedirs(DOWNLOAD_DIR,exist_ok = True)

def download_youtube_audio(url :str) ->str:
    output_path = os.path.join(DOWNLOAD_DIR, "%(title)s.%(ext)s")
    ydl_opts = {
        "format": "bestaudio/best",
        "outtmpl": output_path,
        "postprocessors": [
            {
                "key": "FFmpegExtractAudio",
                "preferredcodec": "wav",
                "preferredquality": "192",
            }
        ],
        "quiet": True,
    }
    with yt_dlp.YoutubeDL(ydl_opts) as ydl:
        info = ydl.extract_info(url, download=True)
        filename = os.path.splitext(ydl.prepare_filename(info))[0] + ".wav"
    return filename


def convert_audio_to_wav(input_path: str) -> str:
    output_path = os.path.splitext(input_path)[0] + "_converted.wav"
    audio = AudioSegment.from_file(input_path)
    audio = audio.set_channels(1).set_frame_rate(16000)
    audio.export(output_path, format="wav")
    return output_path



def chunk_audio(wav_path:str, chunk_minutes : int = 20) -> list:
    audio = AudioSegment.from_wav(wav_path)
    chunk_length_ms = chunk_minutes * 60 * 1000
    chunks = []

    for i in range(0, len(audio), chunk_length_ms):
        chunk = audio[i:i + chunk_length_ms]
        chunk_path = f"{wav_path}_chunk{i}.wav"
        chunk.export(chunk_path, format="wav")

        chunks.append(chunk_path)

    return chunks

def cleanup_audio_files(chunks: list | None = None, clear_downloads: bool = True) -> int:
    """Remove temporary downloaded/converted WAV files and chunks without touching user originals."""
    downloads_abs = os.path.abspath(DOWNLOAD_DIR)
    targets = set()

    if chunks:
        for chunk_path in chunks:
            targets.add(chunk_path)
            parent = re.sub(r"_chunk\d+\.wav$", "", chunk_path)
            if parent != chunk_path:
                parent_abs = os.path.abspath(parent)
                if parent_abs.startswith(downloads_abs + os.sep) or parent.endswith("_converted.wav"):
                    targets.add(parent)

    if clear_downloads and os.path.isdir(DOWNLOAD_DIR):
        for entry in os.listdir(DOWNLOAD_DIR):
            entry_path = os.path.join(DOWNLOAD_DIR, entry)
            if os.path.isfile(entry_path):
                targets.add(entry_path)

    removed = 0
    freed_bytes = 0
    for path in targets:
        try:
            if os.path.isfile(path):
                freed_bytes += os.path.getsize(path)
                os.remove(path)
                removed += 1
        except OSError:
            pass

    if removed:
        freed_mb = freed_bytes / (1024 * 1024)
        print(f"Cleaned up {removed} temporary audio file(s) ({freed_mb:.1f} MB freed).")
    return removed


def process_audio(source : str) -> list:
    cleanup_audio_files(clear_downloads=True)
    if source.startswith("http") or source.startswith("https://"):
        print("Detected YouTube URL. Downloading audio...")
        wav_path = download_youtube_audio(source)
    else:
        print("Detected local audio file. Converting to WAV...")
        wav_path = convert_audio_to_wav(source)
    print("Chunking audio")

    chunks = chunk_audio(wav_path)
    print(f"Audio ready - {len(chunks)} chunks created.")
    return chunks
