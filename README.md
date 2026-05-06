# Twitch Bot

A Twitch chat bot built with Python featuring an integrated music player. Streams YouTube audio through yt-dlp and VLC, automatically fills the queue using YouTube Mix, normalizes volume between tracks, and provides chat commands for queue management — with a permission system for owner and moderators.

---

## Requirements

- Python 3.10+
- [VLC media player](https://www.videolan.org/)
- [Node.js](https://nodejs.org/) (required by yt-dlp for some videos)
- A [Twitch Developer Application](https://dev.twitch.tv/console)

---

## Installation

### 1. Clone the repository

```bash
git clone https://github.com/AlekseiXM/Twitch-Bot.git
cd Twitch-Bot
```

### 2. Create and activate a virtual environment

```bash
python -m venv venv
```

**Windows:**
```bash
venv\Scripts\activate
```

**Linux/Mac:**
```bash
source venv/bin/activate
```

### 3. Install dependencies

```bash
pip install -r requirements.txt
```

> Main dependencies: `twitchAPI`, `yt-dlp`

---

## Configuration

Create the file `backend/config.py` based on the template below.  
**Never commit this file to the repository.**

```python
# backend/config.py

CLIENT_ID = 'your_twitch_client_id'
APP_SECRET = 'your_twitch_app_secret'
TARGET_CHANNEL = 'your_channel_name'

VLC_PATH = r"C:\Program Files\VideoLAN\VLC\vlc.exe"   # path to vlc.exe
NODE_PATH = r"C:\Program Files\nodejs\node.exe"        # path to node.exe

YOUTUBE_COOKIES_FROM_BROWSER = None
YOUTUBE_COOKIES_FILE = "./cookies.txt"                 # optional, for age-restricted videos

OWNER_USER = "your_twitch_username"

You will use your account as a chat bot, creating and receiving automated messages. Your account will not be affected when you start a live stream.
```

### Configuration fields

| Field | Description |
|---|---|
| `CLIENT_ID` | Client ID from your Twitch Developer Application |
| `APP_SECRET` | Secret generated in your Twitch Developer Application |
| `TARGET_CHANNEL` | Channel name the bot will join (without #) |
| `VLC_PATH` | Full path to the VLC executable on your machine |
| `NODE_PATH` | Full path to the Node.js executable on your machine |
| `YOUTUBE_COOKIES_FROM_BROWSER` | Browser name to extract cookies from, or `None` |
| `YOUTUBE_COOKIES_FILE` | Path to a cookies.txt file for age-restricted videos |
| `OWNER_USER` | Your Twitch username — has full access to all commands |

### Getting your Twitch credentials

1. Go to [dev.twitch.tv/console](https://dev.twitch.tv/console)
2. Click **Register Your Application**
3. Set OAuth Redirect URL to `http://localhost:17563`
4. Copy the **Client ID** and generate a **New Secret**

---

## Running

```bash
python -m backend.main
```

On first run, a browser window will open for Twitch OAuth authentication.

---

## Chat Commands

### Available to everyone

| Command | Description |
|---|---|
| `!play <name or URL>` | Adds a song to the priority queue |
| `!currentsong` | Shows the currently playing song |
| `!queue` | Shows the next song in queue |
| `!uptime` | Shows how long the stream has been live |
| `!game` | Shows the current game being played |
| `!lurk` | Lurk command with random responses |
| `!comandos` | Lists all available commands |

### Moderators and owner only

| Command | Description |
|---|---|
| `!skip` | Skips the current song |
| `!remove <position>` | Removes a song from the queue by position |
| `!s2 @username` | Checks if a Twitch user is live and what they are playing |

### Owner only

| Command | Description |
|---|---|
| `!toggle <on/off> <command>` | Enables or disables commands in chat |

---

## Music Player

- Plays audio from YouTube via **yt-dlp** piped directly into **VLC** — no files saved to disk
- Automatically fills the queue using **YouTube Mix** based on recently played songs
- Volume is set to **50%** with automatic normalization between tracks via VLC's `normvol` filter
- Tracks already played are remembered to avoid repetition (up to 200 songs per session)

---

## .gitignore

Make sure your `config.py` is never committed:

```
backend/config.py
venv/
__pycache__/
*.pyc
cookies.txt
```
