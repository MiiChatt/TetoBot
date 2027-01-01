import re
import asyncio
import yt_dlp
import importlib
import discord
from discord import app_commands
import os
import wavelink
from pathlib import Path
from dotenv import load_dotenv 
import sys
from importlib.metadata import version

print("python:", sys.executable)
print("davey:", version("davey"), "| PyNaCl:", version("PyNaCl"), "| discord.py:", version("discord.py"))

load_dotenv(dotenv_path=Path(__file__).resolve().parent / "TetoBot.env", override=True)

token = os.getenv("DISCORD_TOKEN")
rcon_host = os.getenv("RCON_HOST", "127.0.0.1")
rcon_port = int(os.getenv("RCON_PORT", "25575"))
rcon_password = os.getenv("RCON_PASSWORD", "")
lavalink_password = os.getenv("LAVALINK_PASSWORD", "")

if not token:
    raise RuntimeError("DISCORD_TOKEN is missing from enviroment or .env")

if not lavalink_password:
    raise RuntimeError("LAVALINK_PASSWORD is missing from environment or .env")

loop_enabled = {}
current_audio = {}
volume_level = {}

try:
    MCRcon = getattr(importlib.import_module("mcrcon"), "MCRcon")
except ImportError:
    MCRcon = None

client = discord.Client(intents=discord.Intents.default())
tree = app_commands.CommandTree(client)

@tree.command(name="register", description="<Minecraft Nickname>") #Este comando esat sin acabar porque esta hecho para añadirlo a la whitelist de un servidor.
async def register(interaction: discord.Interaction, nickname: str):
    if not re.fullmatch(r"[A-Za-z0-9_]{3,16}", nickname):
        await interaction.response.send_message("Is not a valid Minecraft nickname.", ephemeral=True)
        return

    if MCRcon is None:
        await interaction.response.send_message("The support of the whitelist is not enabled.", ephemeral=True)
        return

    with MCRcon(rcon_host, rcon_password, rcon_port) as mc:
        mc.command(f"whitelist add {nickname}")

    role = discord.utils.get(interaction.guild.roles, name="Player")
    await interaction.user.add_roles(role)
    await interaction.response.send_message(f"Done! {nickname} is whitelisted.", ephemeral=True)

@client.event
async def on_ready():
    if not wavelink.Pool.nodes:
        node = wavelink.Node(uri="http://127.0.0.1:2333", password=lavalink_password)
        await wavelink.Pool.connect(nodes=[node], client=client)
    await tree.sync()

@client.event
async def on_wavelink_node_ready(payload: wavelink.NodeReadyEventPayload):
    print(f"Lavalink node ready: {payload.node.identifier}")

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

    loop_enabled[interaction.guild.id] = False

    voice_client = interaction.guild.voice_client
    if voice_client is None:
        voice_client = await interaction.user.voice.channel.connect()

    options = {
        "format": "bestaudio/best", 
        "noplaylist": True, 
        "remote_components": ["ejs:github"],
        "outtmpl": "downloads/%(id)s.%(ext)s"
    }

    def get_info():
        with yt_dlp.YoutubeDL(options) as ydl:
            info = ydl.extract_info(url, download=True)
            return ydl.prepare_filename(info)

    file_path = await asyncio.to_thread(get_info)

    await interaction.followup.send("Teto is now singing, yay!")
    play_song(voice_client, interaction.guild.id, file_path)
    
    await asyncio.sleep(3)
    print("connected:", voice_client.is_connected(), "| playing:", voice_client.is_playing())

@tree.command(name="testsound", description="Test: plays a fixed mp3")
async def testsound(interaction: discord.Interaction):
    await interaction.response.defer()

    loop_enabled[interaction.guild.id] = False

    if interaction.user.voice is None:
        await interaction.followup.send("Join a voice channel first!")
        return

    voice_client = interaction.guild.voice_client
    if voice_client is None:
        voice_client = await interaction.user.voice.channel.connect()

    play_song(voice_client, interaction.guild.id, "c:/Users/Chris/Desktop/Blue.mp3")
    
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
    
    loop_enabled[interaction.guild.id] = False
    
    voice_client.stop()
    print("connected:", voice_client.connected(), "| playing", voice_client.playing())
    if not voice_client.  playing():
        print("Song was stopped")
        await interaction.followup.send("Teto stops singing now. Teto hopes you enjoyed her voice!")
        return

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

    loop_enabled[interaction.guild.id] = False

    await voice_client.disconnect()
    print("connected:", voice_client.connected())
    await interaction.followup.send("Teto will leave you alone now, Teto is sorry...")

@tree.command(name="loop", description="Teto sings the song in non-stop mode!")
async def loop(interaction: discord.Interaction):

    guild_id = interaction.guild.id
    loop_enabled[guild_id] = not loop_enabled.get(guild_id, False)

    state = "on" if loop_enabled[guild_id] else "off"
    await interaction.response.send_message(f"Teto's non-stop mode is now {state}")

def play_song(voice_client, guild_id, audio_url):
    current_audio[guild_id] = audio_url
    ffmpeg_options = {"options": "-vn"}
    if audio_url.startswith("http"):
        ffmpeg_options["before_options"] = "-reconnect 1 -reconnect_streamed 1 -reconnect_delay_max 5"

    source = discord.PCMVolumeTransformer(
        discord.FFmpegPCMAudio(audio_url, **ffmpeg_options, stderr=sys.stderr),
        volume=volume_level.get(guild_id, 1.0),
    )
    voice_client.play(source, after=lambda error: song_finished(voice_client, guild_id, error))

def song_finished(voice_client, guild_id, error):
    if error:
        print(f"Player error: {error}")
        return

    if loop_enabled.get(guild_id, False) and voice_client.is_connected():
        print("Loop is on, playing the song")
        play_song(voice_client, guild_id, current_audio[guild_id])
        return

async def fade(source, start, end, seconds=1.5, steps=15):
    step_size = (end - start) / steps
    for i in range(steps):
        source.volume = start + step_size * (i + 1)
        print(f"Volume: {source.volume:.2f}", end="\r", flush=True)
        await asyncio.sleep(seconds / steps)
    source.volume = end

@tree.command(name="volume", description="Teto sings louder or softer, Teto guesses...")
async def volume(interaction: discord.Interaction, volume: int):
    await interaction.response.defer()

    if interaction.user.voice is None:
        await interaction.followup.send("Join a voice channel first!")
        return

    if interaction.guild.voice_client is None:
        await interaction.followup.send("Teto is not in your voice channel, tee-hee!")
        return
    
    if not interaction.guild.voice_client.is_playing():
        await interaction.followup.send("Teto ain't singing right now... Suggest Teto a song to chant!")
        return

    if volume < 0 or volume > 100:
        await interaction.followup.send("Teto thinks Teto is not able to sing even louder or softer... " \
        "Be kind to Teto.")
        return

    volume_level[interaction.guild.id] = volume / 100
    interaction.guild.voice_client.source.volume = volume / 100
    await interaction.followup.send(f"Teto now sings at her {volume}%")
    print(f"volume {volume}%")

@tree.command(name="pause", description="Teto pauses her singing temporarily, oh...")
async def pause(interaction: discord.Interaction):
    await interaction.response.defer()

    if interaction.user.voice is None:
        await interaction.followup.send("Join a voice channel first!")
        return

    if interaction.guild.voice_client is None:
        await interaction.followup.send("Teto is not in your voice channel, tee-hee!")
        return

    if not interaction.guild.voice_client.is_playing():
        await interaction.followup.send("Teto can't pause because Teto is not singing")
        return

    voice_client = interaction.guild.voice_client
    if voice_client is not None and voice_client.is_playing():
        source = voice_client.source
        original = source.volume
        await fade(source, original, 0.0)
        voice_client.pause()
        source.volume = original
        await interaction.followup.send("Teto takes a little break to drink healthy water...")

        print("Is playing?", voice_client.is_playing())
        if not voice_client.is_playing():
            print("Pause is on")
            return
    else:
        await interaction.followup.send("Teto isn't singing right now")
        return

@tree.command(name="resume", description="Teto resumes her singing!")
async def resume(interaction: discord.Interaction):
    await interaction.response.defer()

    if interaction.user.voice is None:
        await interaction.followup.send("Join a voice channel first!")
        return

    if interaction.guild.voice_client is None:
        await interaction.followup.send("Teto is not in your voice channel, tee-hee!")
        return

    voice_client = interaction.guild.voice_client
    if voice_client.is_paused():
        source = voice_client.source
        original = source.volume
        source.volume = 0.0
        voice_client.resume()
        await interaction.followup.send("Teto has already drunk water, Teto will continue singing!")
        await fade(source, 0.0, original)

        print("Is paused?", voice_client.is_paused())
        if voice_client.is_paused() is False:
            print("Song resumed")
            return
    else:
        await interaction.followup.send("Teto isn't taking her break from singing currently, tee-hee!")
        return

@tree.command(name="lplay", description="like testsound but for lavalink")
async def lplay(interaction: discord.Interaction, query: str):
    await interaction.response.defer()

    if interaction.user.voice is None:
        await interaction.followup.send("Join a voice channel first!")
        return

    query = query.strip()
    channel = interaction.user.voice.channel
    vc = interaction.guild.voice_client

    # If already connected with plain discord.VoiceClient (from /join or /play), swap cleanly for /lplay testing
    if vc is not None and not isinstance(vc, wavelink.Player):
        await vc.disconnect(force=True)
        vc = None

    if vc is None:
        player = await channel.connect(cls=wavelink.Player)
    else:
        player = vc
        if player.channel != channel:
            await player.move_to(channel)

    try:
        if query.startswith(("http://", "https://")):
            tracks = await wavelink.Playable.search(query)
        else:
            tracks = await wavelink.Playable.search(query, source=wavelink.TrackSource.YouTube)

    except wavelink.exceptions.LavalinkLoadException as exc:
        print(f"Lavalink could not load that: {exc}")
        await interaction.followup.send("Lavalink couldn't load that link, try another one!")
        return
    except Exception as exc:
        print(f"Lavalink track search failed: {exc}")
        await interaction.followup.send("Teto couldn't reach Lavalink while looking for that track.")
        return

    if not tracks:
        await interaction.followup.send("Teto found nothing, tee-hee!")
        return

    if isinstance(tracks, wavelink.Playlist):
        track = tracks.tracks[0]
        label = f"{tracks.name} — {track.title}"
    else:
        track = tracks[0]
        label = track.title

    try:
        await player.play(track)
    except Exception as exc:
        print(f"Lavalink playback failed: {exc}")
        await interaction.followup.send("Teto couldn't start that track.")
        return

    await interaction.followup.send(f"Now playing: {label}")

#fuck this shit

client.run(token)