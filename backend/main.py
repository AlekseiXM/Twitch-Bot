from twitchAPI.chat import Chat, EventData, ChatCommand
from twitchAPI.type import AuthScope, ChatEvent
from twitchAPI.oauth import UserAuthenticator
from twitchAPI.twitch import Twitch

import yt_dlp
import asyncio
import datetime
from backend import config
from backend import player
from backend import extracommands
from backend import state
from backend.extracommands import guardado

USER_SCOPE = [
    AuthScope.CHAT_READ,
    AuthScope.CHAT_EDIT,
]

start_time = None


# ---------------- COMMANDS ----------------

@guardado
async def play_command(cmd: ChatCommand):
    query = (cmd.parameter or "").strip()

    if not query:
        await cmd.reply("❌ Use: !play <link ou nome>")
        return

    try:
        def fetch():
            with yt_dlp.YoutubeDL(player.get_ydl_opts()) as ydl:
                if not query.startswith("http"):
                    info = ydl.extract_info(f"ytsearch1:{query}", download=False)
                    return info["entries"][0]
                return ydl.extract_info(query, download=False)

        info = await asyncio.to_thread(fetch)
        url = f"https://www.youtube.com/watch?v={info['id']}"
        title = info.get("title", "Desconhecida")

        player.priority_queue.append({"url": url, "title": title, "from_priority": True})
        player.start_player_loop()

        await cmd.reply(f"➕ {title}")

    except Exception as e:
        print("ERRO PLAY:", e)
        await cmd.reply("❌ Erro ao buscar música")


@guardado
async def skip_command(cmd: ChatCommand):
    player.skip_requested = True
    await cmd.reply("⏭️ Pulado")


@guardado
async def currentsong_command(cmd: ChatCommand):
    if player.current_song_title:
        await cmd.reply(f"🎵 Tocando agora: {player.current_song_title}")
    else:
        await cmd.reply("Nada tocando no momento")


@guardado
async def queue_command(cmd: ChatCommand):
    fila_completa = player.priority_queue + player.queue

    if not fila_completa:
        print("📭 Fila vazia")
    else:
        print("🎶 Fila completa:")
        for i, item in enumerate(fila_completa, 1):
            title = item["title"] or item["url"]
            origem = "⭐" if i <= len(player.priority_queue) else "🔄"
            print(f"  {origem} {i}. {title}")

    if not fila_completa:
        await cmd.reply("📭 Nenhuma música na fila")
    else:
        proxima = fila_completa[0]
        title = proxima["title"] or "Carregando..."
        origem = "⭐" if player.priority_queue else "🔄"
        await cmd.reply(f"{origem} Próxima: {title}")


@guardado
async def remove_command(cmd: ChatCommand):
    param = (cmd.parameter or "").strip()

    if not param.isdigit():
        print("🎶 Fila atual para remoção:")
        for i, item in enumerate(player.queue, 1):
            title = item["title"] or item["url"]
            print(f"  {i}. {title}")
        await cmd.reply("❌ Use: !remove <número da posição>")
        return

    index = int(param) - 1

    if index < 0 or index >= len(player.queue):
        await cmd.reply(f"❌ Posição inválida. A fila tem {len(player.queue)} música(s)")
        return

    item = player.queue.pop(index)
    vid = player.get_video_id(item["url"])
    title = item["title"] or item["url"]

    if vid:
        player.queued_videos.discard(vid)

    print(f"🗑️  Removido posição {index + 1}: {title}")
    await cmd.reply(f"🗑️ Removido da posição {index + 1}")


@guardado
async def uptime_command(cmd: ChatCommand):
    try:
        stream = None
        async for s in state.bot.get_streams(user_login=[config.TARGET_CHANNEL]):
            stream = s
            break

        if not stream:
            await cmd.reply("📴 Live offline")
            return

        agora = datetime.datetime.now(datetime.timezone.utc)
        delta = agora - stream.started_at
        h, m = divmod(int(delta.total_seconds()) // 60, 60)
        await cmd.reply(f"⏱️ Live há {h}h {m}min")

    except Exception as e:
        print("ERRO UPTIME:", e)
        await cmd.reply("❌ Erro ao buscar uptime")


@guardado
async def game_command(cmd: ChatCommand):
    game = getattr(config, "CURRENT_GAME", None)
    await cmd.reply(f"🎮 {game}" if game else "🎮 Jogo não configurado")


@guardado
async def clip_command(cmd: ChatCommand):
    await cmd.reply("✂️ Clip: em breve")


@guardado
async def comandos_command(cmd: ChatCommand):
    todos = [
        "play", "queue", "remove", "currentsong",
        "skip", "uptime", "game", "clip", "lurk", "comandos", "s2"
    ]
    is_owner = cmd.user.name.lower() == config.OWNER_USER.lower()

    if is_owner:
        disponiveis = [f"!{c}" for c in todos]
    else:
        disponiveis = [f"!{c}" for c in todos if c not in extracommands.disabled_commands]

    await cmd.reply("📋 Comandos: " + " | ".join(disponiveis))


# ---------------- READY ----------------

async def on_ready(event: EventData):
    global start_time
    start_time = datetime.datetime.now()
    await event.chat.join_room(config.TARGET_CHANNEL)
    print("✅ Bot pronto")


# ---------------- RUN ----------------

async def run_bot():
    twitch = await Twitch(config.CLIENT_ID, config.APP_SECRET)

    token, refresh = await UserAuthenticator(twitch, USER_SCOPE).authenticate()
    await twitch.set_user_authentication(token, USER_SCOPE, refresh)

    state.bot = twitch  # ✅ disponível globalmente

    chat = await Chat(twitch)

    chat.register_event(ChatEvent.READY, on_ready)
    chat.register_command("play", play_command)
    chat.register_command("skip", skip_command)
    chat.register_command("currentsong", currentsong_command)
    chat.register_command("queue", queue_command)
    chat.register_command("remove", remove_command)
    chat.register_command("uptime", uptime_command)
    chat.register_command("game", game_command)
    chat.register_command("clip", clip_command)
    chat.register_command("comandos", comandos_command)
    chat.register_command("lurk", extracommands.lurk_command)
    chat.register_command("toggle", extracommands.toggle_command)
    chat.register_command("s2", extracommands.status_command)

    chat.start()

    try:
        while True:
            await asyncio.sleep(1)
    except (KeyboardInterrupt, asyncio.CancelledError):
        pass
    finally:
        chat.stop()
        await twitch.close()


if __name__ == "__main__":
    asyncio.run(run_bot())