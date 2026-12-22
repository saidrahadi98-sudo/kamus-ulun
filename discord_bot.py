"""Kamus Ulun on Discord. Run:  python discord_bot.py

Slash command:  /arti kata:handak
The bot is online only while this program is running.
"""
import asyncio
import os

import discord
from discord import app_commands
from dotenv import load_dotenv

from src.lookup import find, format_answer
from src.translate import format_translation, translate

load_dotenv(override=True)
TOKEN = os.getenv("DISCORD_TOKEN")
if not TOKEN:
    raise SystemExit("DISCORD_TOKEN is missing in .env")

intents = discord.Intents.default()          # slash commands need no special intents
client = discord.Client(intents=intents)
tree = app_commands.CommandTree(client)


@client.event
async def on_ready():
    # Copy the commands to every server the bot is in, so they appear right away.
    for guild in client.guilds:
        tree.copy_global_to(guild=guild)
        await tree.sync(guild=guild)
    print(f"Online as {client.user}. Commands synced to {len(client.guilds)} server(s).")


@tree.command(name="arti", description="Cari arti kata Banjar (dialek Kuala)")
@app_commands.describe(kata="Satu kata Banjar, contoh: handak")
async def arti(interaction: discord.Interaction, kata: app_commands.Range[str, 1, 50]):
    if len(kata.split()) > 1:
        await interaction.response.send_message(
            "Tulis satu kata saja dulu, contoh: `/arti kata:handak`.", ephemeral=True)
        return
    reply = format_answer(find(kata))
    await interaction.response.send_message(reply[:1900])

@tree.command(name="terjemah", description="Jelaskan satu kalimat Banjar (dialek Kuala) kata per kata")
@app_commands.describe(kalimat="Satu kalimat Banjar, contoh: ulun handak bajalan")
async def terjemah(interaction: discord.Interaction, kalimat: app_commands.Range[str, 1, 200]):
    await interaction.response.defer(thinking=True)           # Discord shows "sedang berpikir..."
    try:
        # the AI call blocks, so run it in a worker thread and keep the bot responsive
        result = await asyncio.to_thread(translate, kalimat)
        reply = format_translation(result)
    except Exception as e:
        reply = f"Maaf, ada kesalahan saat memproses kalimat ini ({type(e).__name__})."
    await interaction.followup.send(reply[:1900], allowed_mentions=discord.AllowedMentions.none())


client.run(TOKEN)