import discord
from discord.ext import commands
from discord import app_commands
import asyncio

intents = discord.Intents.default()
intents.message_content = True
bot = commands.Bot(command_prefix='!', intents=intents)

# Store server data
server_data = {}

@bot.event
async def on_ready():
    print(f'✅ {bot.user} is online!')
    print(f'🆔 Bot ID: {bot.user.id}')
    
    try:
        synced = await bot.tree.sync()
        print(f'✅ Synced {len(synced)} slash command(s)')
    except Exception as e:
        print(f"❌ Error syncing commands: {e}")

# /copyui command - FOR SOURCE SERVER (where you want to copy FROM)
@bot.tree.command(name="copyui", description="Copy this server's structure")
@app_commands.checks.has_permissions(administrator=True)
async def copyui(interaction: discord.Interaction):
    """Save server structure from source server"""
    try:
        await interaction.response.defer(thinking=True)
        
        guild = interaction.guild
        server_id = guild.id
        
        # Store server structure
        server_data[server_id] = {
            "name": guild.name,
            "categories": [],
            "created_at": discord.utils.utcnow().isoformat()
        }
        
        # Get all categories and channels
        for category in guild.categories:
            category_data = {
                "name": category.name,
                "position": category.position,
                "text_channels": [],
                "voice_channels": []
            }
            
            # Text channels
            for channel in category.text_channels:
                category_data["text_channels"].append({
                    "name": channel.name,
                    "topic": channel.topic or "",
                    "position": channel.position,
                    "nsfw": channel.nsfw
                })
            
            # Voice channels
            for channel in category.voice_channels:
                category_data["voice_channels"].append({
                    "name": channel.name,
                    "position": channel.position,
                    "user_limit": channel.user_limit
                })
            
            server_data[server_id]["categories"].append(category_data)
        
        # Get uncategorized channels
        uncategorized = []
        for channel in guild.channels:
            if channel.category is None and not isinstance(channel, discord.CategoryChannel):
                uncategorized.append({
                    "name": channel.name,
                    "type": "text" if isinstance(channel, discord.TextChannel) else "voice"
                })
        
        server_data[server_id]["uncategorized"] = uncategorized
        
        # Create embed
        embed = discord.Embed(
            title="📋 Server Structure Copied!",
            description=f"Copied from **{guild.name}**",
            color=discord.Color.green()
        )
        
        total_channels = sum(
            len(cat["text_channels"]) + len(cat["voice_channels"]) 
            for cat in server_data[server_id]["categories"]
        ) + len(server_data[server_id]["uncategorized"])
        
        embed.add_field(name="Categories", value=len(server_data[server_id]["categories"]), inline=True)
        embed.add_field(name="Total Channels", value=total_channels, inline=True)
        embed.add_field(name="Server ID", value=f"`{server_id}`", inline=True)
        
        embed.set_footer(text="Use /paste in target server to apply this structure")
        
        await interaction.followup.send(embed=embed)
        print(f"✅ Copied structure from {guild.name} ({server_id})")
        
    except Exception as e:
        await interaction.followup.send(f"❌ Error: {str(e)[:100]}")
        print(f"Error in copyui: {e}")

# /paste command - FOR TARGET SERVER (where you want to paste TO)
@bot.tree.command(name="paste", description="Paste copied server structure")
@app_commands.checks.has_permissions(administrator=True)
async def paste(interaction: discord.Interaction, server_id: str = None):
    """Apply copied structure to this server"""
    try:
        await interaction.response.defer(thinking=True)
        
        target_guild = interaction.guild
        
        if not server_data:
            await interaction.followup.send("❌ No server data copied yet!\nUse `/copyui` in source server first.")
            return
        
        # Use provided server_id or the first one
        if server_id:
            try:
                source_id = int(server_id)
                if source_id not in server_data:
                    await interaction.followup.send(f"❌ No data found for server ID: `{server_id}`")
                    return
                source_data = server_data[source_id]
            except ValueError:
                await interaction.followup.send("❌ Invalid server ID format!")
                return
        else:
            # Use first available data
            source_id = list(server_data.keys())[0]
            source_data = server_data[source_id]
        
        await interaction.followup.send(f"🏗️ Applying structure from **{source_data['name']}**...")
        
        # Delete existing channels first
        deleted = 0
        for channel in list(target_guild.channels):
            try:
                await channel.delete()
                deleted += 1
                await asyncio.sleep(0.3)
            except:
                continue
        
        await interaction.channel.send(f"🗑️ Deleted {deleted} old channels")
        await asyncio.sleep(2)
        
        # Create categories and channels
        created_channels = 0
        
        for category_data in source_data["categories"]:
            # Create category
            new_category = await target_guild.create_category(
                name=category_data["name"],
                position=category_data.get("position", 0)
            )
            
            # Create text channels
            for tc in category_data["text_channels"]:
                await new_category.create_text_channel(
                    name=tc["name"],
                    topic=tc.get("topic", ""),
                    nsfw=tc.get("nsfw", False)
                )
                created_channels += 1
                await asyncio.sleep(0.3)
            
            # Create voice channels
            for vc in category_data["voice_channels"]:
                await new_category.create_voice_channel(
                    name=vc["name"],
                    user_limit=vc.get("user_limit", 0)
                )
                created_channels += 1
                await asyncio.sleep(0.3)
        
        # Create uncategorized channels
        for channel in source_data.get("uncategorized", []):
            try:
                if channel["type"] == "text":
                    await target_guild.create_text_channel(channel["name"])
                else:
                    await target_guild.create_voice_channel(channel["name"])
                created_channels += 1
                await asyncio.sleep(0.3)
            except:
                continue
        
        # Success message
        embed = discord.Embed(
            title="✅ Server Structure Pasted!",
            description=f"Applied to **{target_guild.name}**",
            color=discord.Color.blue()
        )
        
        embed.add_field(name="Source Server", value=source_data["name"], inline=True)
        embed.add_field(name="Categories Created", value=len(source_data["categories"]), inline=True)
        embed.add_field(name="Channels Created", value=created_channels, inline=True)
        
        embed.set_footer(text=f"Copied from Server ID: {source_id}")
        
        await interaction.channel.send(embed=embed)
        print(f"✅ Pasted structure to {target_guild.name}")
        
    except Exception as e:
        await interaction.followup.send(f"❌ Error: {str(e)[:100]}")
        print(f"Error in paste: {e}")

# /list command - Show all copied servers
@bot.tree.command(name="list", description="Show all copied servers")
async def list_servers(interaction: discord.Interaction):
    """List all available server templates"""
    if not server_data:
        embed = discord.Embed(
            title="📭 No Server Data",
            description="Use `/copyui` in a server first to copy its structure",
            color=discord.Color.orange()
        )
        await interaction.response.send_message(embed=embed)
        return
    
    embed = discord.Embed(
        title="📋 Copied Servers",
        description="Use `/paste <server_id>` to apply",
        color=discord.Color.purple()
    )
    
    for server_id, data in server_data.items():
        total_channels = sum(
            len(cat["text_channels"]) + len(cat["voice_channels"]) 
            for cat in data["categories"]
        ) + len(data.get("uncategorized", []))
        
        embed.add_field(
            name=f"📁 {data['name']}",
            value=f"ID: `{server_id}`\nCategories: {len(data['categories'])}\nChannels: {total_channels}",
            inline=False
        )
    
    await interaction.response.send_message(embed=embed)

# /clean command - Clear stored data
@bot.tree.command(name="clean", description="Clear all copied server data")
@app_commands.checks.has_permissions(administrator=True)
async def clean(interaction: discord.Interaction):
    """Clear stored server data"""
    server_data.clear()
    embed = discord.Embed(
        title="🧹 Data Cleared",
        description="All copied server data has been removed",
        color=discord.Color.red()
    )
    await interaction.response.send_message(embed=embed)
    print("🧹 Cleared all server data")

# /help command
@bot.tree.command(name="help", description="Show all commands")
async def help_command(interaction: discord.Interaction):
    """Show help message"""
    embed = discord.Embed(
        title="🤖 Server Copy Bot Help",
        description="Copy server structure between servers",
        color=discord.Color.blue()
    )
    
    embed.add_field(
        name="🔧 **SETUP**",
        value="1. Add bot to BOTH servers\n2. Ensure bot has Admin permissions",
        inline=False
    )
    
    embed.add_field(
        name="📋 **COMMANDS**",
        value="""
        **/copyui** - Copy current server's structure (use in SOURCE server)
        **/paste** - Apply copied structure (use in TARGET server)
        **/list** - Show all copied servers
        **/clean** - Clear all stored data
        **/help** - Show this help
        """,
        inline=False
    )
    
    embed.add_field(
        name="🚀 **QUICK START**",
        value="1. Go to source server → `/copyui`\n2. Go to target server → `/paste`",
        inline=False
    )
    
    embed.set_footer(text="Bot must be in both servers with Admin permissions")
    
    await interaction.response.send_message(embed=embed)

# Error handler
@bot.tree.error
async def on_app_command_error(interaction: discord.Interaction, error):
    if isinstance(error, app_commands.MissingPermissions):
        await interaction.response.send_message("❌ You need **Administrator** permissions!", ephemeral=True)
    else:
        await interaction.response.send_message(f"❌ Error: {str(error)[:100]}", ephemeral=True)
        print(f"Slash command error: {error}")

# Run bot
TOKEN = ""
bot.run(TOKEN)
