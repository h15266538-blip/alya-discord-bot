discord.py
python-dotenvpip
install -r requirements.txtdiscord.py>=2.4,<3.0
aiosqlite>=0.20,<1.0
python-dotenv>=1.0,<2.0
JOKES = [
    "Por que a flor é tão boa em matemática? Porque sabe contar pétalas! 🌷",
    "O que o biscoito disse para o leite? Você me completa! 🥛",
    "Por que o computador ganhou um abraço? Porque precisava de carinho no sistema. 💻",
    "Qual é o animal mais organizado? A formiga, porque trabalha em equipe. 🐜",
    "O que uma nuvem disse para a outra? Hoje estou meio carregada! ☁️",
]
CHALLENGES = [import aiosqlite
import os
import random
import logging
from datetime import date

import discord
from discord import app_commands
from discord.ext import commands
from dotenv import load_dotenv

from database import Database
from fun_data import JOKES, CHALLENGES, PERSONALITIES, PETS, EIGHT_BALL

load_dotenv()
TOKEN = os.getenv("DISCORD_TOKEN", "").strip()
GUILD_ID = os.getenv("GUILD_ID", "").strip()
DB_PATH = os.getenv("DATABASE_PATH", "mimi.sqlite3")
logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s: %(message)s")
log = logging.getLogger("mimi")

intents = discord.Intents.default()
intents.guilds = True
intents.members = True
intents.message_content = True

class MimiBot(commands.Bot):
    def __init__(self):
        super().__init__(command_prefix="!", intents=intents)
        self.db = Database(DB_PATH)
        self.xp_cooldowns = {}

    async def setup_hook(self):
        await self.db.initialize()
        if GUILD_ID:
            guild = discord.Object(id=int(GUILD_ID))
            self.tree.copy_global_to(guild=guild)
            await self.tree.sync(guild=guild)
            log.info("Comandos sincronizados no servidor %s", GUILD_ID)
        else:
            await self.tree.sync()
            log.info("Comandos globais sincronizados; a publicação pode demorar.")

    async def close(self):
        await self.db.close()
        await super().close()

bot = MimiBot()

@bot.event
async def on_ready():
    log.info("Mimi está online como %s (%s)", bot.user, bot.user.id)
    await bot.change_presence(activity=discord.Game(name="espalhando carinho e estrelinhas ✨"))

@bot.event
async def on_message(message: discord.Message):
    if message.author.bot or message.guild is None:
        return
    key = (message.guild.id, message.author.id)
    now = discord.utils.utcnow().timestamp()
    if now - bot.xp_cooldowns.get(key, 0) >= 60:
        await bot.db.add_xp(message.guild.id, message.author.id, random.randint(5, 12))
        bot.xp_cooldowns[key] = now
    await bot.process_commands(message)

@bot.tree.command(name="ajuda", description="Mostra os comandos da Mimi.")
async def ajuda(interaction: discord.Interaction):
    embed = discord.Embed(title="🌷 Cantinho da Alya", description="Oiê! Separei algumas coisinhas fofas para alegrar seu dia. 💗", color=discord.Color.from_rgb(255, 150, 190))
    embed.add_field(name="Diversão", value="`/dado` `/piada` `/8ball` `/desafio` `/personalidade` `/ship`", inline=False)
    embed.add_field(name="Comunidade", value="`/ranking` `/perfil` `/daily` `/pet`", inline=False)
    embed.set_footer(text="Alya • feito com carinho e estrelinhas ✨")
    await interaction.response.send_message(embed=embed, ephemeral=True)

@bot.tree.command(name="dado", description="Role um dado.")
@app_commands.describe(lados="Quantidade de lados, de 2 a 100")
async def dado(interaction: discord.Interaction, lados: app_commands.Range[int, 2, 100] = 6):
    await interaction.response.send_message(f"🎲 Saiu **{random.randint(1, lados)}** em um dado de {lados} lados! 🍀")

@bot.tree.command(name="piada", description="Receba uma piadinha da Alya.")
async def piada(interaction: discord.Interaction):
    await interaction.response.send_message(f"🌼 {random.choice(JOKES)}")

@bot.tree.command(name="8ball", description="Faça uma pergunta à bola mística.")
@app_commands.describe(pergunta="O que você deseja saber?")
async def eight_ball(interaction: discord.Interaction, pergunta: str):
    safe = discord.utils.escape_markdown(pergunta)
    await interaction.response.send_message(f"🔮 **Pergunta:** {safe}\n**Alya prevê:** {random.choice(EIGHT_BALL)}")

@bot.tree.command(name="desafio", description="Receba um desafio leve e divertido.")
async def desafio(interaction: discord.Interaction):
    await interaction.response.send_message(f"💌 **Um desafio carinhoso:** {random.choice(CHALLENGES)}")

@bot.tree.command(name="personalidade", description="Descubra sua personalidade fofinha do dia.")
async def personalidade(interaction: discord.Interaction):
    await interaction.response.send_message(f"🎀 {interaction.user.mention}, hoje você é {random.choice(PERSONALITIES)}! 💗")

@bot.tree.command(name="ship", description="Cria uma dupla aleatória, só por diversão.")
@app_commands.describe(pessoa1="Primeira pessoa", pessoa2="Segunda pessoa")
async def ship(interaction: discord.Interaction, pessoa1: discord.Member, pessoa2: discord.Member):
    score = random.randint(0, 100)
    await interaction.response.send_message(f"🧸 **Teste de dupla safadinha**\n{pessoa1.mention} + {pessoa2.mention}\nCompatibilidade de amizade: **{score}%**! É só uma brincadeira aleatória. 🌷")

@bot.tree.command(name="daily", description="Resgate suas MimiCoins diárias.")
async def daily(interaction: discord.Interaction):
    if interaction.guild is None:
        return await interaction.response.send_message("Use este comando dentro de um servidor. 💗", ephemeral=True)
    amount = random.randint(30, 75)
    ok, _ = await bot.db.claim_daily(interaction.guild.id, interaction.user.id, amount, date.today().isoformat())
    if not ok:
        return await interaction.response.send_message("Você já recebeu seu mimo de hoje! Volte amanhã. 💗", ephemeral=True)
    profile = await bot.db.get_profile(interaction.guild.id, interaction.user.id)
    await interaction.response.send_message(f"Obaaa! Você recebeu **{amount} MimiCoins**. Saldo: **{profile['coins']}**. 🌷")

@bot.tree.command(name="perfil", description="Veja seu XP, nível e moedas.")
@app_commands.describe(membro="Membro que deseja consultar")
async def perfil(interaction: discord.Interaction, membro: discord.Member | None = None):
    if interaction.guild is None:
        return await interaction.response.send_message("Use este comando dentro de um servidor.", ephemeral=True)
    target = membro or interaction.user
    data = await bot.db.get_profile(interaction.guild.id, target.id)
    level = int((data["xp"] / 100) ** 0.5) + 1
    embed = discord.Embed(title=f"🌸 Perfil de {target.display_name}", color=discord.Color.from_rgb(255, 150, 190))
    embed.set_thumbnail(url=target.display_avatar.url)
    embed.add_field(name="Nível", value=str(level))
    embed.add_field(name="XP", value=str(data["xp"]))
    embed.add_field(name="MimiCoins", value=str(data["coins"]))
    await interaction.response.send_message(embed=embed)

@bot.tree.command(name="ranking", description="Veja o ranking de XP do servidor.")
async def ranking(interaction: discord.Interaction):
    if interaction.guild is None:
        return await interaction.response.send_message("Use este comando dentro de um servidor.", ephemeral=True)
    rows = await bot.db.leaderboard(interaction.guild.id)
    if not rows:
        return await interaction.response.send_message("O ranking está começando! Mande mensagens para ganhar XP. 🌱")
    lines = []
    for i, row in enumerate(rows, 1):
        member = interaction.guild.get_member(row["user_id"])
        name = member.display_name if member else f"Membro {row['user_id']}"
        lines.append(f"**{i}.** {discord.utils.escape_markdown(name)} — {row['xp']} XP")
    embed = discord.Embed(title="🏆 Ranking da Alya", description="\n".join(lines), color=discord.Color.gold())
    await interaction.response.send_message(embed=embed)

@bot.tree.command(name="pet", description="Adote um mascote virtual.")
async def pet(interaction: discord.Interaction):
    emoji, name, description = random.choice(PETS)
    await interaction.response.send_message(f"{emoji} **Você adotou {name}!**\n{description}\nCuide muito bem do seu amiguinho! 💕")

if __name__ == "__main__":
    if not TOKEN or TOKEN == "COLE_SEU_TOKEN_AQUI":
        raise SystemExit("Token ausente! Abra .env e preencha DISCORD_TOKEN com o token do bot.")
    bot.run(TOKEN)
@bot.tree.command(name="ping", description="Testa se a Alya está online")
async def ping(interaction: discord.Interaction):
    await interaction.response.send_message("Pong! 🩷 Alya está funcionando!")


if __name__ == "__main__":
    if not TOKEN or TOKEN == "COLE_SEU_TOKEN_AQUI":
        raise SystemExit("Token ausente! Abra .env e preencha DISCORD_TOKEN com o token do bot.")
    bot.run(TOKEN)



class Database:
    def __init__(self, path: str):
        self.path = path
        self.conn = None

    async def initialize(self):
        self.conn = await aiosqlite.connect(self.path)
        self.conn.row_factory = aiosqlite.Row
        await self.conn.execute("""
            CREATE TABLE IF NOT EXISTS profiles (
                guild_id INTEGER NOT NULL,
                user_id INTEGER NOT NULL,
                xp INTEGER NOT NULL DEFAULT 0,
                coins INTEGER NOT NULL DEFAULT 0,
                last_daily TEXT,
                PRIMARY KEY (guild_id, user_id)
            )
        """)
        await self.conn.commit()

    async def close(self):
        if self.conn:
            await self.conn.close()

    async def ensure_profile(self, guild_id: int, user_id: int):
        await self.conn.execute(
            "INSERT OR IGNORE INTO profiles (guild_id, user_id) VALUES (?, ?)",
            (guild_id, user_id),
        )

    async def add_xp(self, guild_id: int, user_id: int, amount: int):
        await self.ensure_profile(guild_id, user_id)
        await self.conn.execute(
            "UPDATE profiles SET xp = xp + ? WHERE guild_id = ? AND user_id = ?",
            (amount, guild_id, user_id),
        )
        await self.conn.commit()

    async def get_profile(self, guild_id: int, user_id: int):
        await self.ensure_profile(guild_id, user_id)
        await self.conn.commit()
        cur = await self.conn.execute(
            "SELECT xp, coins FROM profiles WHERE guild_id = ? AND user_id = ?",
            (guild_id, user_id),
        )
        row = await cur.fetchone()
        return dict(row)

    async def claim_daily(self, guild_id: int, user_id: int, amount: int, today: str):
        await self.ensure_profile(guild_id, user_id)
        cur = await self.conn.execute(
            "SELECT last_daily FROM profiles WHERE guild_id = ? AND user_id = ?",
            (guild_id, user_id),
        )
        row = await cur.fetchone()
        if row["last_daily"] == today:
            await self.conn.commit()
            return False, row["last_daily"]
        await self.conn.execute(
            "UPDATE profiles SET coins = coins + ?, last_daily = ? WHERE guild_id = ? AND user_id = ?",
            (amount, today, guild_id, user_id),
        )
        await self.conn.commit()
        return True, today

    async def leaderboard(self, guild_id: int, limit: int = 10):
        cur = await self.conn.execute(
            "SELECT user_id, xp FROM profiles WHERE guild_id = ? ORDER BY xp DESC LIMIT ?",
            (guild_id, limit),
        )
        return [dict(row) for row in await cur.fetchall()]

    "Envie um emoji que represente seu humor hoje. 💗",
    "Compartilhe uma música que melhora seu dia. 🎶",
    "Conte uma coisinha boa que aconteceu hoje. 🌼",
    "Invente um nome fofo para uma estrelinha. ⭐",
    "Mande um GIF de um bichinho adorável. 🐾",
    "Deixe um elogio sincero para alguém do servidor. 💌",
]
PERSONALITIES = [
    "um coelhinho que distribui biscoitos",
    "uma estrelinha que ilumina até a segunda-feira",
    "um ursinho especialista em carinho",
    "uma capivara tranquila tomando chá",
    "um gatinho que ronrona quando recebe elogios",
    "uma fadinha que adora flores",
]
PETS = [
    ("🐰", "Pompom", "Adora cenourinhas, cochilos e fazer novos amigos."),
    ("🐱", "Nuvem", "Acha que toda caixa é uma casinha."),
    ("🐻", "Melzinho", "Distribui carinho e guarda biscoitos."),
    ("🐥", "Piu-Piu", "Pequenino, curioso e muito feliz em conhecer você."),
    ("🦊", "Canela", "Adora passeios tranquilos e folhas coloridas."),
    ("🐼", "Mochi", "Especialista em pausas para lanchinhos."),
]
EIGHT_BALL = [
    "Sim! A Mimi está torcendo por você. 💗",
    "Parece uma ótima ideia; vá com calma e carinho.",
    "As estrelinhas dizem que há boas possibilidades. ✨",
    "Talvez! Respire fundo e pense com carinho.",
    "A resposta ainda está se formando numa nuvenzinha. ☁️",
    "A Mimi acha que você consegue, mas não se cobre demais.",
    "Hoje o universo recomenda um lanchinho antes de decidir. 🍪",
]
