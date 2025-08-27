import os
import discord
from discord.ext import commands
from discord import app_commands
from dotenv import load_dotenv
import asyncpg

load_dotenv()

TOKEN = os.getenv("DISCORD_TOKEN")
DATABASE_URL = os.getenv("DATABASE_URL")
GUILD_ID = int(os.getenv("GUILD_ID"))

WELCOME_CHANNEL_NAME = os.getenv("WELCOME_CHANNEL_NAME", "welcome")
RULES_CHANNEL_NAME = os.getenv("RULES_CHANNEL_NAME", "rules")
MOD_LOG_CHANNEL_NAME = os.getenv("MOD_LOG_CHANNEL_NAME", "mod-logs")

intents = discord.Intents.default()
intents.members = True
intents.message_content = True

bot = commands.Bot(command_prefix="!", intents=intents)

# Connect to DB
async def get_db():
    return await asyncpg.connect(DATABASE_URL)

@bot.event
async def on_ready():
    guild = discord.Object(id=GUILD_ID)
    try:
        bot.tree.copy_global_to(guild=guild)
        await bot.tree.sync(guild=guild)
        print(f"Warden is online as {bot.user}")
    except Exception as e:
        print(f"Error syncing commands: {e}")

# Auto-role + Welcome
@bot.event
async def on_member_join(member: discord.Member):
    guild = member.guild
    role = discord.utils.get(guild.roles, name="Seed")
    if role:
        await member.add_roles(role)

    channel = discord.utils.get(guild.text_channels, name=WELCOME_CHANNEL_NAME)
    if channel:
        await channel.send(f"📖 Welcome {member.mention} to the Library of Enoch!")

# Bad word filter
BAD_WORDS_QUERY = "SELECT word FROM bad_words"

@bot.event
async def on_message(message):
    if message.author.bot:
        return

    conn = await get_db()
    words = await conn.fetch(BAD_WORDS_QUERY)
    await conn.close()

    bad_words = [row["word"] for row in words]

    for word in bad_words:
        if word.lower() in message.content.lower():
            await message.delete()
            log_channel = discord.utils.get(message.guild.text_channels, name=MOD_LOG_CHANNEL_NAME)
            if log_channel:
                await log_channel.send(f"🚫 {message.author.mention} used a forbidden word in {message.channel.mention}.")
            return
    
    await bot.process_commands(message)

# /help_warden command
@bot.tree.command(name="help_warden", description="Show Warden features")
async def help_warden(interaction: discord.Interaction):
    embed = discord.Embed(title="📜 Warden Commands", color=discord.Color.blue())
    embed.add_field(name="Auto-Role", value="Assigns **Seed** role to new members.", inline=False)
    embed.add_field(name="Welcome", value="Sends welcome messages to #welcome.", inline=False)
    embed.add_field(name="Bad Word Filter", value="Deletes forbidden words and logs them in #mod-logs.", inline=False)
    embed.add_field(name="Rules", value="Keeps #rules with server rules.", inline=False)
    await interaction.response.send_message(embed=embed, ephemeral=True)

bot.run(TOKEN)
