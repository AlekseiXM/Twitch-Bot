import random
from functools import wraps
from twitchAPI.chat import ChatCommand
from backend import config
from backend import state


# ---------------- ESTADO ----------------

disabled_commands = {"skip", "remove"}
OWNER = config.OWNER_USER


# ---------------- DECORATOR ----------------

def guardado(func=None, *, apenas_mod=False):
    def decorator(f):
        @wraps(f)
        async def wrapper(cmd: ChatCommand):
            is_owner = cmd.user.name.lower() == OWNER.lower()
            is_mod = cmd.user.mod or is_owner
            is_disabled = cmd.name.lower() in disabled_commands

            if is_disabled and not is_owner:
                return

            if apenas_mod and not is_mod:
                return

            await f(cmd)
        return wrapper

    if func is not None:
        return decorator(func)
    return decorator


# ---------------- ADMIN ----------------

async def toggle_command(cmd: ChatCommand):
    if cmd.user.name.lower() != OWNER.lower():
        return

    args = (cmd.parameter or "").strip().split()

    if not args or args[0] not in ("on", "off"):
        print("❌ Use: !toggle <on/off> <comando1> <comando2> ...")
        return

    action = args[0]
    nomes = args[1:]

    if not nomes:
        print("❌ Informe ao menos um comando")
        return

    for nome in nomes:
        nome = nome.lower()
        if action == "off":
            disabled_commands.add(nome)
        else:
            disabled_commands.discard(nome)

    lista = ", ".join(f"!{n}" for n in nomes)
    emoji = "🔴" if action == "off" else "🟢"
    status = "desativado" if action == "off" else "ativado"
    print(f"{emoji} {lista} {status}")


# ---------------- COMMANDS ----------------

@guardado
async def lurk_command(cmd: ChatCommand):
    responses = [
        "Lurking 👀",
        "Modo lurk ativado 🛋️",
        "Fica tranquilo aí 😎",
        "Lurkando nas sombras 🕶️",
    ]
    await cmd.reply(random.choice(responses))


@guardado(apenas_mod=True)
async def status_command(cmd: ChatCommand):
    param = (cmd.parameter or "").strip().lstrip("@")

    if not param:
        print("❌ Use: !s2 @usuario")
        return

    try:
        user = None
        async for u in state.bot.get_users(logins=[param]):
            user = u
            break

        if not user:
            await cmd.reply(f"❌ Usuário '{param}' não encontrado no Twitch")
            return

        stream = None
        async for s in state.bot.get_streams(user_login=[param]):
            stream = s
            break

        if not stream:
            await cmd.reply(f"📴 {user.display_name} está offline")
        else:
            game = stream.game_name or "sem categoria"
            await cmd.reply(f"🔴 {user.display_name} está ao vivo em: {game}")

    except Exception as e:
        print("ERRO S2:", e)
        await cmd.reply("❌ Erro ao buscar status")