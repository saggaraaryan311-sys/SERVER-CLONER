import discord
from discord.ext import commands
import asyncio

intents = discord.Intents.all()
bot = commands.Bot(command_prefix='!', intents=intents)

# Your source server ID
SOURCE_SERVER_ID = 1434466442497097862

@bot.event
async def on_ready():
    print(f'✅ {bot.user} is online!')
    print(f'📋 Source Server ID: {SOURCE_SERVER_ID}')
    print('Commands: !copyfromsource, !copymychannels, !deletenew, !test')

@bot.command()
async def test(ctx):
    """Test if bot works"""
    await ctx.send("✅ Bot is working!")
    print(f"Test command by {ctx.author}")

@bot.command()
@commands.has_permissions(administrator=True)
async def copyfromsource(ctx):
    """DIRECT copy from your source server"""
    try:
        # Get source server
        source_guild = bot.get_guild(SOURCE_SERVER_ID)
        if not source_guild:
            await ctx.send(f"❌ Bot not in source server {SOURCE_SERVER_ID}")
            return
        
        target_guild = ctx.guild
        
        await ctx.send(f"📋 **Copying from: {source_guild.name}**")
        await ctx.send(f"🎯 **To: {target_guild.name}**")
        
        # First delete all channels in target
        await ctx.send("🗑️ Step 1: Cleaning target server...")
        deleted = 0
        for channel in list(target_guild.channels):
            if channel != ctx.channel:  # Don't delete command channel
                try:
                    await channel.delete()
                    deleted += 1
                    await asyncio.sleep(0.2)
                except:
                    continue
        
        await ctx.send(f"✅ Deleted {deleted} old channels")
        await asyncio.sleep(2)
        
        # Get all channels from source
        await ctx.send("📥 Step 2: Fetching source channels...")
        
        # Group by category
        categories = {}
        uncategorized = []
        
        for channel in source_guild.channels:
            if isinstance(channel, discord.CategoryChannel):
                categories[channel] = []
            elif channel.category:
                if channel.category in categories:
                    categories[channel.category].append(channel)
            else:
                uncategorized.append(channel)
        
        await ctx.send(f"📊 Found: {len(categories)} categories, {len(uncategorized)} uncategorized channels")
        
        # Create categories in target
        await ctx.send("🏗️ Step 3: Creating categories...")
        category_map = {}
        
        for source_cat in categories.keys():
            try:
                new_cat = await target_guild.create_category(
                    name=source_cat.name,
                    position=source_cat.position
                )
                category_map[source_cat] = new_cat
                await asyncio.sleep(0.3)
            except Exception as e:
                print(f"Failed to create category {source_cat.name}: {e}")
        
        # Create channels under categories
        await ctx.send("🔨 Step 4: Creating channels...")
        created = 0
        
        for source_cat, channels in categories.items():
            if source_cat in category_map:
                new_cat = category_map[source_cat]
                
                for channel in channels:
                    try:
                        if isinstance(channel, discord.TextChannel):
                            await new_cat.create_text_channel(
                                name=channel.name,
                                topic=channel.topic if channel.topic else "",
                                nsfw=channel.nsfw,
                                slowmode_delay=channel.slowmode_delay
                            )
                            created += 1
                            
                        elif isinstance(channel, discord.VoiceChannel):
                            await new_cat.create_voice_channel(
                                name=channel.name,
                                user_limit=channel.user_limit,
                                bitrate=min(channel.bitrate, target_guild.bitrate_limit)
                            )
                            created += 1
                        
                        await asyncio.sleep(0.3)
                        
                    except Exception as e:
                        print(f"Failed to create {channel.name}: {e}")
                        continue
        
        # Create uncategorized channels
        for channel in uncategorized:
            try:
                if isinstance(channel, discord.TextChannel):
                    await target_guild.create_text_channel(
                        name=channel.name,
                        topic=channel.topic if channel.topic else ""
                    )
                elif isinstance(channel, discord.VoiceChannel):
                    await target_guild.create_voice_channel(
                        name=channel.name
                    )
                created += 1
                await asyncio.sleep(0.3)
            except:
                continue
        
        await ctx.send(f"🎉 **COPY COMPLETE!** Created {created} channels")
        await ctx.send("✅ Your server should now look like the source server!")
        
    except Exception as e:
        await ctx.send(f"❌ Error: {str(e)[:150]}")
        print(f"Error: {e}")

@bot.command()
@commands.has_permissions(administrator=True)
async def copymychannels(ctx):
    """Simplified copy - just channels without categories"""
    try:
        source_guild = bot.get_guild(SOURCE_SERVER_ID)
        if not source_guild:
            await ctx.send("❌ Bot not in source server!")
            return
        
        target_guild = ctx.guild
        
        await ctx.send("🚀 Fast copying channels...")
        
        # Quick delete
        for channel in list(target_guild.channels):
            if channel != ctx.channel:
                try:
                    await channel.delete()
                except:
                    pass
        
        await asyncio.sleep(1)
        
        # Copy only channel names
        created = 0
        for channel in source_guild.channels:
            if not isinstance(channel, discord.CategoryChannel):
                try:
                    if isinstance(channel, discord.TextChannel):
                        await target_guild.create_text_channel(channel.name)
                    elif isinstance(channel, discord.VoiceChannel):
                        await target_guild.create_voice_channel(channel.name)
                    created += 1
                except:
                    continue
        
        await ctx.send(f"✅ Copied {created} channels!")
        
    except Exception as e:
        await ctx.send(f"Error: {e}")

@bot.command()
@commands.has_permissions(administrator=True)
async def deletenew(ctx):
    """Delete all channels except this one"""
    guild = ctx.guild
    
    deleted = 0
    for channel in list(guild.channels):
        if channel != ctx.channel:
            try:
                await channel.delete()
                deleted += 1
            except:
                continue
    
    await ctx.send(f"🗑️ Deleted {deleted} channels")

@bot.command()
async def serverinfo(ctx):
    """Show source server info"""
    source_guild = bot.get_guild(SOURCE_SERVER_ID)
    if source_guild:
        embed = discord.Embed(
            title=f"📋 Source Server: {source_guild.name}",
            color=discord.Color.blue()
        )
        embed.add_field(name="ID", value=source_guild.id, inline=False)
        embed.add_field(name="Channels", value=len(source_guild.channels), inline=False)
        embed.add_field(name="Members", value=source_guild.member_count, inline=False)
        await ctx.send(embed=embed)
    else:
        await ctx.send("❌ Bot not in source server")

# Error handling
@bot.event
async def on_command_error(ctx, error):
    if isinstance(error, commands.MissingPermissions):
        await ctx.send("❌ You need ADMIN permissions!")
    else:
        print(f"Error: {error}")

# Run bot
TOKEN = "MTQ1ODY5NzMxOTExNjU3NDg5Mw.Ge0twR.29fsFphkNB6hCtkJGFcHSFqZU4xN_kuoqLZ0o0"
bot.run(TOKEN)
