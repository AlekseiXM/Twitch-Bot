from urllib.parse import urlparse, parse_qs
from collections import deque
import asyncio
import subprocess
import yt_dlp
import random
from backend import config


# ---------------- ESTADO ----------------

queue = []          # cada item: {"url": "...", "title": None}
priority_queue = [] # cada item: {"url": "...", "title": None}

current_song_title = None
current_song_url = None

played_videos = deque(maxlen=200)
queued_videos = set()
recent_seeds = []

MAX_SEEDS = 5

play_task_running = False
skip_requested = False
last_played_url = None


# ---------------- CONFIG ----------------

AUTOLOAD_THRESHOLD = 5
AUTOLOAD_AMOUNT = 5
MAX_QUEUE_SIZE = 20


# ---------------- YTDLP ----------------

def get_ydl_opts(noplaylist=True):
    opts = {
        "quiet": True,
        "format": "bestaudio/best",
        "noplaylist": noplaylist,
    }

    if getattr(config, "NODE_PATH", None):
        opts["js_runtimes"] = {"node": {"path": config.NODE_PATH}}

    if getattr(config, "YOUTUBE_COOKIES_FILE", None):
        opts["cookiefile"] = config.YOUTUBE_COOKIES_FILE

    return opts


# ---------------- HELPERS ----------------

def get_video_id(url):
    return parse_qs(urlparse(url).query).get("v", [None])[0]


def get_next_url():
    if priority_queue:
        return priority_queue.pop(0)
    elif queue:
        return queue.pop(0)
    return None


# ---------------- RESOLVE TÍTULOS ----------------

async def _resolve_title(item: dict):
    try:
        def fetch():
            with yt_dlp.YoutubeDL(get_ydl_opts()) as ydl:
                info = ydl.extract_info(item["url"], download=False)
                return info.get("title", "Desconhecida")

        item["title"] = await asyncio.to_thread(fetch)
        print(f"📝 Título resolvido: {item['title']}")
    except:
        item["title"] = item["url"]


async def _resolve_all_titles():
    for item in queue:
        if item["title"] is None:
            await _resolve_title(item)
            await asyncio.sleep(0.5)


# ---------------- MIX AUTOMÁTICO ----------------

async def _fill_queue_from(seed_url):
    global queue

    if len(queue) >= MAX_QUEUE_SIZE or not seed_url:
        return

    vid = get_video_id(seed_url)
    if not vid:
        return

    mix_url = f"https://www.youtube.com/watch?v={vid}&list=RD{vid}"

    def fetch():
        opts = get_ydl_opts(noplaylist=False)
        opts["extract_flat"] = True
        opts["playlistend"] = 20
        with yt_dlp.YoutubeDL(opts) as ydl:
            return ydl.extract_info(mix_url, download=False)

    try:
        info = await asyncio.to_thread(fetch)
        entries = info.get("entries", [])
        random.shuffle(entries)

        added = 0
        for e in entries:
            if added >= AUTOLOAD_AMOUNT or len(queue) >= MAX_QUEUE_SIZE:
                break

            entry_vid = e.get("id") if e else None
            if not entry_vid:
                continue

            if entry_vid in played_videos or entry_vid in queued_videos:
                continue

            queued_videos.add(entry_vid)
            queue.append({"url": f"https://www.youtube.com/watch?v={entry_vid}", "title": None})
            added += 1

        print(f"🔄 Mix +{added}")

        # ✅ resolve títulos de toda a fila em background
        asyncio.create_task(_resolve_all_titles())

    except Exception as e:
        print("ERRO MIX:", e)


# ---------------- PLAYER ----------------

async def play_next():
    global last_played_url, skip_requested, current_song_title, current_song_url
    last_auto_url = None 

    while True:
        skip_requested = False

        item = get_next_url()

        if not item:
            await _fill_queue_from(last_played_url)
            await asyncio.sleep(1)
            continue

        url = item["url"]
        vid = get_video_id(url)

        if vid in played_videos:
            continue

        played_videos.append(vid)
        queued_videos.discard(vid)
        last_played_url = url

        came_from_priority = item.get("from_priority", False)
        if not came_from_priority:
            last_auto_url = url

        if vid:
            recent_seeds.append(vid)
            if len(recent_seeds) > MAX_SEEDS:
                recent_seeds.pop(0)

        ytdlp_proc = None
        vlc_proc = None

        try:
            def fetch_info():
                with yt_dlp.YoutubeDL(get_ydl_opts()) as ydl:
                    return ydl.extract_info(url, download=False)

            info = await asyncio.to_thread(fetch_info)

            current_song_title = info.get("title", "Desconhecida")
            current_song_url = url
            print(f"▶️  Tocando: {current_song_title}")

            cmd = ["yt-dlp", "-f", "bestaudio/best", "-o", "-", url]

            if getattr(config, "NODE_PATH", None):
                cmd = ["yt-dlp", "--js-runtimes", f"node://{config.NODE_PATH}",
                       "-f", "bestaudio/best", "-o", "-", url]

            if getattr(config, "YOUTUBE_COOKIES_FILE", None):
                cmd.extend(["--cookies", config.YOUTUBE_COOKIES_FILE])

            ytdlp_proc = subprocess.Popen(cmd, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL)
            vlc_proc = subprocess.Popen(
                [config.VLC_PATH, "-", "--play-and-exit",
                 "--qt-start-minimized",
                 "--volume=50",
                 "--audio-filter=normvol, equalizer",
                 "--norm-max-level=1.5",
                 "--norm-buff-size=64",
                 "--equalizer-preamp=3",
                 "--equalizer-bands=6 4 3 4 3 0 0 0 0 0"],
                stdin=ytdlp_proc.stdout,
                stderr=subprocess.DEVNULL,
            )

            fill_scheduled = False

            while True:
                if skip_requested or vlc_proc.poll() is not None:
                    break

                if not fill_scheduled and len(queue) <= AUTOLOAD_THRESHOLD:
                    fill_scheduled = True
                    await _fill_queue_from(last_played_url)

                await asyncio.sleep(0.5)

        except Exception as e:
            print("ERRO PLAYER:", e)

        finally:
            if ytdlp_proc:
                ytdlp_proc.kill()
            if vlc_proc:
                vlc_proc.kill()


# ---------------- START ----------------

def start_player_loop():
    global play_task_running

    if not play_task_running:
        play_task_running = True
        asyncio.create_task(play_next())