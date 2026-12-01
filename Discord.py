import re
import asyncio
import yt_dlp
import importlib
import discord
from discord import app_commands

try:
    MCRcon = getattr(importlib.import_module("mcrcon"), "MCRcon")
except ImportError:
    MCRcon = None   # Optional dependency: run `python -m pip install mcrcon` to enable whitelist commands

client = discord.Client(intents=discord.Intents.default())
tree = app_commands.CommandTree(client)

@tree.command(name="register", description="<Minecraft Nickname>")
async def register(interaction: discord.Interaction, nickname: str):
    # Minecraft names: 3-16 characters, letters, numbers and _
    if not re.fullmatch(r"[A-Za-z0-9_]{3,16}", nickname):
        await interaction.response.send_message("No es un nombre valido de Minecraft", ephemeral=True)
        return

    if MCRcon is None:
        await interaction.response.send_message("El soporte para comandos de whitelist no esta habilitado.", ephemeral=True)
        return

    with MCRcon("127.0.0.1", "something-long-and-secret", port=25575) as mc:
        mc.command(f"whitelist add {nickname}")

    role = discord.utils.get(interaction.guild.roles, name="Player")
    await interaction.user.add_roles(role)
    await interaction.response.send_message(f"Done! {nickname} is whitelisted.", ephemeral=True)

@client.event
async def on_ready():
    await tree.sync()

@tree.command(name="join", description="Teto joins your voice channel")
async def join(interaction: discord.Interaction):
    if interaction.user.voice is None:
        await interaction.response.send_message("Tee-hee! Teto suggests you should join a" \
        " voice channel first", ephemeral=True)
        return
    Channel = interaction.user.voice.channel
    await Channel.connect()
    await interaction.response.send_message(f"Teto joins {Channel.name} !")

@tree.command(name="play", description="Teto plays a song from a link, teto guesses...")
async def play(interaction: discord.Interaction, url: str):
    await interaction.response.defer()
    if interaction.user.voice is None:
        await interaction.followup.send("Tee-hee! Teto suggests you should join a" \
        " voice channel first")
        return

    voice_client = interaction.guild.voice_client
    if voice_client is None:
        voice_client = await interaction.user.voice.channel.connect()

    options = {"format": "bestaudio/best", "noplaylist": True, "remote_components": ["ejs:github"]}

    def get_info():
        with yt_dlp.YoutubeDL(options) as ydl:
            return ydl.extract_info(url, download=False)

    info = await asyncio.to_thread(get_info)
    audio_url = info["url"]

    ffmpeg_options = {
        "before_options": "-reconnect 1 -reconnect_streamed 1 -reconnect_delay_max 5",
        "options": "-vn",
    }
    source = discord.FFmpegPCMAudio(audio_url, **ffmpeg_options)

    await interaction.followup.send("Teto is now singing, yay!")
    voice_client.play(source, after=lambda error: print(f"Player finished. Error: {error}"))

    await asyncio.sleep(3)
    print("connected:", voice_client.is_connected(), "| playing:", voice_client.is_playing())

@tree.command(name="testsound", description="Test: plays a fixed mp3")
async def testsound(interaction: discord.Interaction):
    await interaction.response.defer()

    if interaction.user.voice is None:
        await interaction.followup.send("Join a voice channel first!")
        return

    voice_client = interaction.guild.voice_client
    if voice_client is None:
        voice_client = await interaction.user.voice.channel.connect()

    source = discord.FFmpegPCMAudio("https://www.soundhelix.com/examples/mp3/SoundHelix-Song-1.mp3")
    voice_client.play(source)

    await asyncio.sleep(3)
    print("connected:", voice_client.is_connected(), "| playing:", voice_client.is_playing())
    await interaction.followup.send("Test started")  

@tree.command(name= "stop", description= "Teto stops singing in the voice channel")
async def stop(interaction: discord.Interaction):
    await interaction.response.defer()

    if interaction.user.voice is None:
        await interaction.followup.send("Join a voice channel first!")
        return

    voice_client = interaction.guild.voice_client
    if voice_client is None:
        await interaction.followup.send("Teto is not in your voice channel, tee-hee!")
        return

    voice_client.stop()
    await interaction.followup.send("Teto stops singing now. Teto hopes you enjoyed her voice!")

@tree.command(name="leave", description="Teto leaves the voice channel")
async def leave(interaction: discord.Interaction):
    await interaction.response.defer()

    if interaction.user.voice is None:
        await interaction.followup.send("Join a voice channel first!")
        return

    voice_client = interaction.guild.voice_client
    if voice_client is None:
        await interaction.followup.send("Teto is not actually in your voice channel, tee-hee!")
        return

    await voice_client.disconnect()
    await interaction.followup.send("Teto will leave you alone now, Teto is sorry...")

client.run("MTU3MTYzNTI2ODA0ODUyMzMzNA.GGCAxK.NcOZas0omcnPkuyVAZDAYipNfkLGuThJLwgyXE")