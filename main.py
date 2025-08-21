import discord
from discord.ext import commands
import logging
import os
from dotenv import load_dotenv
import asyncio
from aiohttp import web

# Load environment variables
load_dotenv()

# Import bot components
from bot.sql_database import SQLDatabase
from bot.quest_manager import QuestManager
from bot.leaderboard_manager import LeaderboardManager
from bot.config import ChannelConfig
from bot.user_stats import UserStatsManager
from bot.role_rewards import RoleRewardManager
from bot.team_quest_manager import TeamQuestManager
from bot.bounty_manager import BountyManager


from bot.commands import UnifiedBotCommands
from bot.events import setup_events
from bot.welcome_manager import WelcomeManager
from bot.role_commands import setup_role_commands
from bot.mentor_quest_manager import MentorQuestManager
from bot.mentor_commands import MentorCommands
from bot.mentor_channel_manager import MentorChannelManager

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler('bot.log'),
        logging.StreamHandler()
    ]
)

logger = logging.getLogger(__name__)

class UnifiedQuestLeaderboardBot(commands.Bot):
    """Unified Quest and Leaderboard Discord Bot"""
    
    def __init__(self):
        # Bot intents
        intents = discord.Intents.default()
        intents.message_content = True
        intents.members = True
        intents.guilds = True
        
        super().__init__(
            command_prefix='!',  # Fallback prefix for text commands
            intents=intents,
            help_command=None,  # Disable default help command
            case_insensitive=True
        )
        
        # Initialize managers
        self.database = None
        self.quest_manager = None
        self.leaderboard_manager = None
        self.channel_config = None
        self.user_stats_manager = None
        self.role_reward_manager = None
        self.team_quest_manager = None
        self.bounty_manager = None
        self.welcome_manager = None
        self.mentor_quest_manager = None
        self.mentor_channel_manager = None


        
    async def setup_hook(self):
        """Initialize bot components"""
        try:
            logger.info("🚀 Starting bot initialization...")
            
            # Initialize database
            database_url = os.getenv('DATABASE_URL')
            if not database_url:
                logger.error("❌ DATABASE_URL environment variable not set!")
                return
            
            self.database = SQLDatabase(database_url)
            success = await self.database.initialize()
            if not success:
                logger.error("❌ Failed to initialize database!")
                return
            
            logger.info("✅ Database initialized successfully")
            
            # Initialize managers
            self.quest_manager = QuestManager(self.database)
            self.leaderboard_manager = LeaderboardManager(self.database)
            self.leaderboard_manager.bot = self  # Pass bot reference for guild access
            self.channel_config = ChannelConfig(self.database)
            self.user_stats_manager = UserStatsManager(self.database)
            self.role_reward_manager = RoleRewardManager(self, self.leaderboard_manager)
            self.team_quest_manager = TeamQuestManager(self.database)
            self.bounty_manager = BountyManager(self.database)
            self.mentor_quest_manager = MentorQuestManager(self.database)
            self.mentor_channel_manager = MentorChannelManager(self.database)
            self.welcome_manager = WelcomeManager(self.database, self.quest_manager, self.mentor_channel_manager)


            
            # Initialize team quest database tables
            await self.team_quest_manager.initialize_database()
            
            # Initialize mentor quest database tables
            await self.mentor_quest_manager.initialize_mentor_quest_tables()
            
            # Initialize welcome automation tables
            await self.welcome_manager.initialize_welcome_tables()
            

            
            logger.info("✅ All managers initialized")
            
            # Add command cog
            await self.add_cog(UnifiedBotCommands(
                self,
                self.quest_manager,
                self.channel_config,
                self.user_stats_manager,
                self.leaderboard_manager,
                self.role_reward_manager,
                self.team_quest_manager,
                self.bounty_manager,

            ))
            
            logger.info("✅ Commands loaded")
            
            # Setup events
            setup_events(self, self.leaderboard_manager, self.welcome_manager)
            logger.info("✅ Events configured")
            
            # Setup role commands
            setup_role_commands(self, self.role_reward_manager)
            logger.info("✅ Role commands configured")
            
            # Add mentor system commands
            await self.add_cog(MentorCommands(self, self.database, self.mentor_quest_manager))
            logger.info("✅ Mentor system commands loaded")
            
            # Setup rank progress commands
            from bot.rank_progress_command import setup_rank_progress_commands
            setup_rank_progress_commands(self, self.database, self.leaderboard_manager)
            logger.info("✅ Rank progress commands configured")
            

            

            
            # Debug: Log all registered commands before syncing
            registered_commands = self.tree.get_commands()
            logger.info(f"🔍 Total commands registered before sync: {len(registered_commands)}")
            
            # Log mentor commands specifically
            mentor_commands = [cmd for cmd in registered_commands if 'mentor' in cmd.name.lower() or 'student' in cmd.name.lower()]
            logger.info(f"🎓 Mentor commands found: {len(mentor_commands)}")
            for cmd in mentor_commands:
                logger.info(f"  🎓 Mentor Command: /{cmd.name} - {cmd.description}")
            
            # Log first 10 overall commands
            for cmd in registered_commands[:10]:  # Show first 10 commands
                logger.info(f"  📝 Command: /{cmd.name} - {cmd.description[:50]}...")
            
            # Start welcome automation background task
            self.loop.create_task(self._welcome_reminder_task())
            logger.info("✅ Welcome automation background task started")
            
            # Sync slash commands globally
            try:
                # First, sync globally without clearing to ensure commands are registered
                logger.info("🔄 Syncing slash commands globally...")
                synced = await self.tree.sync()
                logger.info(f"✅ Synced {len(synced)} slash commands globally")
                
                # If no commands were synced, try guild-specific sync
                if len(synced) == 0:
                    logger.warning("⚠️ No global commands synced, attempting guild-specific sync...")
                    for guild in self.guilds:
                        try:
                            guild_synced = await self.tree.sync(guild=guild)
                            logger.info(f"✅ Synced {len(guild_synced)} commands for guild {guild.name}")
                        except Exception as guild_error:
                            logger.warning(f"⚠️ Failed to sync commands for guild {guild.name}: {guild_error}")
                else:
                    # Also sync for each guild for faster local updates
                    for guild in self.guilds:
                        try:
                            guild_synced = await self.tree.sync(guild=guild)
                            logger.info(f"✅ Guild-specific sync: {len(guild_synced)} commands for {guild.name}")
                        except Exception as guild_error:
                            logger.warning(f"⚠️ Failed guild sync for {guild.name}: {guild_error}")
                        
            except Exception as e:
                logger.error(f"❌ Failed to sync commands: {e}")
                # Try clearing and re-syncing as last resort
                try:
                    logger.info("🔄 Attempting clear and re-sync as fallback...")
                    self.tree.clear_commands(guild=None)
                    await asyncio.sleep(1)  # Brief delay after clearing
                    fallback_synced = await self.tree.sync()
                    logger.info(f"✅ Fallback sync successful: {len(fallback_synced)} commands")
                except Exception as alt_error:
                    logger.error(f"❌ All sync methods failed: {alt_error}")
            
            logger.info("🎉 Bot initialization complete!")
            
        except Exception as e:
            logger.error(f"❌ Error during setup: {e}")
            import traceback
            logger.error(f"Full traceback: {traceback.format_exc()}")
    
    async def on_ready(self):
        """Called when bot is ready"""
        logger.info(f"✅ {self.user} is now online and ready!")
        logger.info(f"📊 Connected to {len(self.guilds)} guilds")
        logger.info(f"👥 Serving {sum(len(guild.members) for guild in self.guilds)} total users")
        
        # Set bot status
        activity = discord.Activity(
            type=discord.ActivityType.watching,
            name="quests and leaderboards"
        )
        await self.change_presence(status=discord.Status.online, activity=activity)
        
        # Initialize leaderboards for all guilds
        for guild in self.guilds:
            try:
                logger.info(f"🔄 Initializing leaderboard for {guild.name}")
                for member in guild.members:
                    if not member.bot and self.leaderboard_manager:
                        await self.leaderboard_manager.add_member(
                            guild.id, member.id, member.display_name
                        )
                logger.info(f"✅ Leaderboard initialized for {guild.name}")
            except Exception as e:
                logger.error(f"❌ Error initializing {guild.name}: {e}")
    
    async def on_guild_join(self, guild):
        """Called when bot joins a new guild"""
        logger.info(f"🆕 Joined new guild: {guild.name} (ID: {guild.id})")
        
        # Initialize leaderboard for new guild
        try:
            member_count = 0
            for member in guild.members:
                if not member.bot and self.leaderboard_manager:
                    await self.leaderboard_manager.add_member(
                        guild.id, member.id, member.display_name
                    )
                    member_count += 1
            
            logger.info(f"✅ Initialized leaderboard for {guild.name} with {member_count} members")
            
        except Exception as e:
            logger.error(f"❌ Error initializing new guild {guild.name}: {e}")
    
    async def on_guild_remove(self, guild):
        """Called when bot leaves a guild"""
        logger.info(f"👋 Left guild: {guild.name} (ID: {guild.id})")
        
        # Cleanup role reward tasks
        if self.role_reward_manager:
            await self.role_reward_manager.cleanup_guild(guild.id)

    
    async def close(self):
        """Cleanup when bot shuts down"""
        logger.info("🛑 Bot shutting down...")
        
        # Cancel role reward tasks
        if self.role_reward_manager:
            for guild_id in list(self.role_reward_manager.active_tasks.keys()):
                await self.role_reward_manager.cleanup_guild(guild_id)

        
        # Close database connections
        if self.database and self.database.pool:
            await self.database.pool.close()
            logger.info("✅ Database connections closed")
        
        await super().close()
        logger.info("✅ Bot shutdown complete")
        
    async def _welcome_reminder_task(self):
        """Background task for welcome automation reminders"""
        await self.wait_until_ready()
        
        while not self.is_closed():
            try:
                if self.welcome_manager:
                    await self.welcome_manager.send_48_hour_reminders(self)
                    logger.debug("🔄 Welcome reminder check completed")
                
                # Run every 2 hours
                await asyncio.sleep(7200)
                
            except Exception as e:
                logger.error(f"❌ Error in welcome reminder task: {e}")
                await asyncio.sleep(7200)  # Continue after error

# Create bot instance
bot = UnifiedQuestLeaderboardBot()

# Error handlers
@bot.event
async def on_error(event, *args, **kwargs):
    """Global error handler"""
    logger.error(f"❌ Error in event {event}: {args}")
    import traceback
    logger.error(f"Full traceback: {traceback.format_exc()}")

@bot.event
async def on_command_error(ctx, error):
    """Command error handler"""
    if isinstance(error, commands.CommandNotFound):
        return  # Ignore unknown commands
    
    logger.error(f"❌ Command error in {ctx.command}: {error}")
    
    if isinstance(error, commands.MissingPermissions):
        await ctx.send("You don't have permission to use this command.", ephemeral=False)
    elif isinstance(error, commands.MissingRequiredArgument):
        await ctx.send(f"Missing required argument: {error.param}", ephemeral=False)
    else:
        await ctx.send("An error occurred while processing your command.", ephemeral=False)

# Health check server for Render.com
async def health_check(request):
    """Simple health check endpoint"""
    return web.Response(text="Discord Bot is running!")

async def start_health_server():
    """Start HTTP server for health checks"""
    app = web.Application()
    app.router.add_get('/', health_check)
    app.router.add_get('/health', health_check)
    
    port = int(os.getenv('PORT', 5000))
    runner = web.AppRunner(app)
    await runner.setup()
    site = web.TCPSite(runner, '0.0.0.0', port)
    await site.start()
    logger.info(f"✅ Health check server started on port {port}")

# Run the bot
async def main():
    """Main function to run the bot"""
    try:
        # Start health check server for Render
        await start_health_server()
        
        # Get bot token
        token = os.getenv('DISCORD_TOKEN')
        if not token:
            logger.error("❌ DISCORD_TOKEN environment variable not set!")
            return
        
        # Start the bot
        await bot.start(token)
        
    except KeyboardInterrupt:
        logger.info("🛑 Bot stopped by user")
    except Exception as e:
        logger.error(f"❌ Fatal error: {e}")
        import traceback
        logger.error(f"Full traceback: {traceback.format_exc()}")
    finally:
        await bot.close()

if __name__ == "__main__":
    # Create event loop and run
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        logger.info("🛑 Application terminated by user")
    except Exception as e:
        logger.error(f"❌ Application error: {e}")