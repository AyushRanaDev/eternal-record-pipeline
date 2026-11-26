# Eternal Record

An automated daily production pipeline that generates, voices, renders, and publishes 90-second vertical cinematic historical & mythological stories to **YouTube Shorts** and **Spotify** (via GitHub Pages RSS).

Repository: [AyushRanaDev/eternal-record-pipeline](https://github.com/AyushRanaDev/eternal-record-pipeline)  
Podcast RSS Feed: `https://ayushranadev.github.io/eternal-record-pipeline/feed.xml`

---

## How the Pipeline Works

The pipeline runs automatically 3 times a day via **GitHub Actions** (`.github/workflows/daily_pipeline.yml`) or can be triggered manually (`workflow_dispatch`):

1. **Script Generation (`modules/script_generator.py`)**
   - Selects a historical leader/figure and fetches ground-truth context from **Wikipedia**.
   - Uses **Groq** / **Google Gemini** (`google-genai`) to write a verified, cinematic 90-second narration script (`script_english.txt`) and episode metadata (`metadata.json`), while tracking used stories in `used_stories.json`.
2. **Voice & Subtitles (`modules/audio_generator.py`)**
   - Converts the script to speech using **Edge-TTS** (`en-US-GuyNeural`) and extracts word-boundary timestamps into `subtitles.srt`.
3. **Visuals & Video Rendering (`modules/video_builder.py`)**
   - Fetches era-appropriate imagery from **Wikipedia**, **Unsplash**, and **Wikimedia Commons**.
   - Processes images with **Pillow**, renders the vertical video with **MoviePy** + **FFmpeg**, and mixes background audio for both YouTube (`final_video.mp4`) and Spotify (`ready-for-spotify/<date>_mixed_audio.mp3`).
4. **YouTube Distribution (`modules/youtube_uploader.py`)**
   - Uploads `final_video.mp4` to YouTube using the **YouTube Data API v3** with OAuth2 credentials.
5. **Spotify / Podcast RSS (`modules/rss_generator.py`)**
   - Copies episode media into `docs/episodes/<date>/` and rebuilds `docs/feed.xml` from scratch with iTunes/podcast namespaces.
   - Commits and pushes `docs/` and `used_stories.json` to `main` (served via **GitHub Pages**), then pings the Anchor/Spotify RSS endpoint.
6. **Failure Alerts**
   - On any pipeline failure, GitHub Actions sends an email alert via Gmail SMTP (`dawidd6/action-send-mail@v3`).

---

## Tech Stack & Integrations

| Category | Tools / Services |
| :--- | :--- |
| **Language & Runtime** | Python 3.10 |
| **LLMs** | Groq (`groq`), Google Gemini (`google-genai`) |
| **Content & Imagery** | Wikipedia (`wikipedia`), Wikimedia Commons, Unsplash API |
| **Text-to-Speech** | `edge-tts` (`en-US-GuyNeural`), `gTTS` |
| **Video & Audio** | `moviepy==1.0.3`, `Pillow==9.5.0`, `FFmpeg` |
| **Distribution** | YouTube Data API v3 (`google-api-python-client`, `google-auth-oauthlib`), GitHub Pages RSS (`docs/feed.xml`), Spotify / Anchor RSS |
| **Automation & CI/CD** | GitHub Actions (`ubuntu-latest`), `dawidd6/action-send-mail@v3` |
| **Utilities** | `python-dotenv`, `requests`, `beautifulsoup4`, `lxml` |

---

## Project Structure

```text
Eternal Record/
├── .github/workflows/
│   └── daily_pipeline.yml      # Scheduled & manual GitHub Actions workflow
├── assets/                     # Static media assets (background music, fonts, etc.)
├── docs/                       # GitHub Pages root (serves feed.xml & episodes/)
│   └── feed.xml                # Auto-generated Podcast RSS feed for Spotify
├── modules/
│   ├── script_generator.py     # Wikipedia + Groq/Gemini script & metadata generator
│   ├── audio_generator.py      # Edge-TTS voiceover & SRT subtitle generator
│   ├── video_builder.py        # Image fetching, MoviePy/FFmpeg rendering & audio mixing
│   ├── youtube_uploader.py     # YouTube Data API v3 uploader
│   ├── rss_generator.py        # Rebuilds docs/feed.xml from docs/episodes/
│   ├── audio_saver.py          # Audio saving helper
│   ├── spotify_uploader.py     # Spotify/podcast helper
│   └── setup_youtube_auth.py   # YouTube OAuth helper
├── output/                     # Per-run generated scripts, images, SRTs, and videos
├── ready-for-spotify/          # Mixed MP3s ready for podcast distribution
├── setup_youtube_auth.py       # Local script to generate YouTube OAuth token.json
├── used_stories.json           # Tracks previously covered stories to avoid repeats
├── requirements.txt            # Python dependencies
└── .env.example                # Template for local environment variables
```

---

## GitHub Actions & Secrets

The workflow (`.github/workflows/daily_pipeline.yml`) runs on `ubuntu-latest` at:
- `30 1 * * *` (7:00 AM IST)
- `30 7 * * *` (1:00 PM IST)
- `30 12 * * *` (6:00 PM IST)

### Required GitHub Repository Secrets

Configure these under **Settings → Secrets and variables → Actions**:

| Secret | Purpose |
| :--- | :--- |
| `GROQ_API_KEY` | Groq API key for script generation |
| `GEMINI_API_KEY` | Google Gemini API key |
| `UNSPLASH_API_KEY` | Unsplash API key for background photography |
| `SARVAM_API_KEY` | Sarvam API key |
| `YOUTUBE_AUTH_TOKEN` | Contents of `token.json` from `setup_youtube_auth.py` |
| `PODBEAN_CLIENT_ID` | Podbean client ID (if used) |
| `PODBEAN_CLIENT_SECRET` | Podbean client secret (if used) |
| `GMAIL_USERNAME` | Gmail address for failure notifications |
| `GMAIL_PASSWORD` | Gmail App Password for failure notifications |

---

## Local Setup

1. **Clone the repository**
   ```bash
   git clone https://github.com/AyushRanaDev/eternal-record-pipeline.git
   cd eternal-record-pipeline
   ```

2. **Create a virtual environment & install dependencies**
   ```bash
   python -m venv .venv
   # Windows:
   .venv\Scripts\activate
   # Linux/macOS:
   source .venv/bin/activate

   pip install -r requirements.txt
   ```
   Make sure **FFmpeg** is installed and available on your `PATH` (or set `FFMPEG_PATH` in `.env`).

3. **Configure environment variables**
   Copy `.env.example` to `.env` and fill in your API keys:
   ```bash
   cp .env.example .env
   ```

4. **Authenticate YouTube (one-time)**
   Place your `youtube_credentials.json` in the project root and run:
   ```bash
   python setup_youtube_auth.py
   ```
   This generates `token.json` for local uploads (and for pasting into the `YOUTUBE_AUTH_TOKEN` GitHub Secret).

5. **Run the pipeline manually**
   ```bash
   python modules/script_generator.py --date 2026-06-11
   python modules/audio_generator.py --date 2026-06-11
   python modules/video_builder.py --date 2026-06-11 --force
   python modules/youtube_uploader.py --date 2026-06-11
   python modules/rss_generator.py --date 2026-06-11
   ```
