import re
import discord
from discord import app_commands
from mcrcon import MCRcon   # pip install mcrcon discord.py

client = discord.Client(intents=discord.Intents.default())
tree = app_commands.CommandTree(client)

@tree.command(name="register", description="<Minecraft Nickname>")
async def register(interaction: discord.Interaction, nickname: str):
    # Minecraft names: 3-16 characters, letters, numbers and _
    if not re.fullmatch(r"[A-Za-z0-9_]{3,16}", nickname):
        await interaction.response.send_message("No es un nombre vZlido de Minecraft", ephemeral=True)
        return

    with MCRcon("127.0.0.1", "something-long-and-secret", port=25575) as mc:
        mc.command(f"whitelist add {nickname}")

    role = discord.utils.get(interaction.guild.roles, name="Player")
    await interaction.user.add_roles(role)
    await interaction.response.send_message(f"Done! {nickname} is whitelisted.", ephemeral=True)

@client.event
async def on_ready():
    await tree.sync()

client.run("MTU3MTYzNTI2ODA0ODUyMzMzNA.Ga8jpV.Vqr9uLC-Aa8aWwTXl8SLxxLqItG6GqgH4K3XMg")