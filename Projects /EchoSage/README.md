# EchoSage

EchoSage turns a long lecture, meeting, or video into notes that are easier to use. Give it a YouTube link or upload an audio/video file, and it creates a transcript, a summary, action items, key decisions, and open questions. You can also ask questions about the recording and export the results.

## What it can do

- Transcribe English audio locally with Whisper.
- Transcribe Hinglish audio with Sarvam AI and translate it to English.
- Create organized notes with Gemini.
- Answer questions using the transcript as its source.
- Export notes as Markdown or PDF, and save the transcript as text.

## What you need

- Python 3.10 or newer
- FFmpeg
- A Gemini API key
- A Sarvam API key if you want to use Hinglish transcription

## Get started

1. Open a terminal in the EchoSage folder.
2. Create and activate a virtual environment:

   ```bash
   python -m venv .venv
   source .venv/bin/activate
   ```

   On Windows, activate it with:

   ```powershell
   .venv\Scripts\activate
   ```

3. Install FFmpeg. On macOS with Homebrew, run `brew install ffmpeg`. On Ubuntu or Debian, run `sudo apt install ffmpeg`.
4. Install the Python packages:

   ```bash
   pip install -r requirements.txt
   ```

5. Copy `.env.example` to `.env` and add your API key:

   ```bash
   cp .env.example .env
   ```

   On Windows, you can use `copy .env.example .env`.

6. Start the app:

   ```bash
   streamlit run app.py
   ```

The app opens in your browser. Choose a YouTube URL or upload an audio/video file, select English or Hinglish, and click **Generate notes**.

## API keys

Add your Gemini key to `.env` as `GEMINI_API_KEY`. You can use `GOOGLE_API_KEY` instead. Hinglish transcription also needs a `SARVAM_API_KEY`. Keep these keys private; do not commit your `.env` file.

## A note about privacy

English transcription uses Whisper on your computer. Hinglish transcription is sent to Sarvam AI, and transcript analysis and question answering use Gemini. Audio files created during processing are cleaned up automatically.
