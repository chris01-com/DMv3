"""
Rank progress commands for checking requirements
"""

import discord
from discord.ext import commands
from discord import app_commands
import logging
from bot.utils import create_success_embed, create_error_embed, create_info_embed, Colors

logger = logging.getLogger(__name__)

def setup_rank_progress_commands(bot, database, leaderboard_manager):
    """Setup rank progress checking commands"""

    @bot.tree.command(name='check_rank_requirements', description='Check your progress towards a specific rank')
    @app_commands.describe(
        rank="The rank you want to check requirements for"
    )
    @app_commands.choices(rank=[
        app_commands.Choice(name="Primordial Demon (2000 points)", value="1382602945752727613"),
        app_commands.Choice(name="Divine Demon (1500 points)", value="1391059979167072286"),
        app_commands.Choice(name="Ancient Demon (1250 points)", value="1391060071189971075"),
        app_commands.Choice(name="Arch Demon (750 points)", value="1268528848740290580"),
        app_commands.Choice(name="True Demon (500 points)", value="1308823860740624384"),
        app_commands.Choice(name="Great Demon (350 points)", value="1391059841505689680"),
        app_commands.Choice(name="Upper Demon (200 points)", value="1308823565881184348"),
        app_commands.Choice(name="Lower Demon (100 points)", value="1266826177163694181"),
    ])
    async def check_rank_requirements(interaction: discord.Interaction, rank: str):
        """Check your progress towards a specific rank"""
        try:
            from bot.utils import ENHANCED_RANK_REQUIREMENTS
            from bot.rank_validator import RankValidator
            
            # Convert rank string to role ID
            try:
                role_id = int(rank)
            except ValueError:
                embed = create_error_embed("Invalid Rank", "The selected rank is not valid.")
                await interaction.response.send_message(embed=embed, ephemeral=True)
                return

            if role_id not in ENHANCED_RANK_REQUIREMENTS:
                embed = create_error_embed("Invalid Rank", "The selected rank is not available.")
                await interaction.response.send_message(embed=embed, ephemeral=True)
                return

            # Find the target Discord role
            target_role = interaction.guild.get_role(role_id)
            if not target_role:
                embed = create_error_embed(
                    "Role Not Found", 
                    f"The Discord role was not found on this server."
                )
                await interaction.response.send_message(embed=embed, ephemeral=True)
                return

            # Check if user already has this specific role
            if target_role in interaction.user.roles:
                embed = create_info_embed(
                    "Already Have This Rank",
                    f"You already have the **{target_role.name}** role!",
                    "You can check requirements for higher ranks."
                )
                await interaction.response.send_message(embed=embed, ephemeral=True)
                return

            # Get user's current points
            user_data = await leaderboard_manager.get_user_stats(interaction.guild.id, interaction.user.id)
            current_points = user_data.get('points', 0) if user_data else 0
            
            # Get rank validation and progress
            rank_validator = RankValidator(database)
            member_role_ids = [role.id for role in interaction.user.roles]
            
            is_valid, validation_errors = await rank_validator.validate_rank_requirements(
                interaction.user.id, interaction.guild.id, role_id, member_role_ids, current_points
            )
            
            progress_summary = await rank_validator.get_rank_progress_summary(
                interaction.user.id, interaction.guild.id, role_id, member_role_ids, current_points
            )
            
            # Create response embed
            if is_valid:
                embed = create_success_embed(
                    f"Ready for {target_role.name}!",
                    "You meet all requirements for this rank.",
                    f"You can now use `/getrank` to request this promotion.\n\n{progress_summary}"
                )
            else:
                embed = create_info_embed(
                    f"Progress towards {target_role.name}",
                    "Here's what you need to complete:",
                    f"**Missing Requirements:**\n" + "\n".join(f"• {error}" for error in validation_errors) + f"\n\n{progress_summary}"
                )
            
            await interaction.response.send_message(embed=embed, ephemeral=True)
            
        except Exception as e:
            logger.error(f"Error in check_rank_requirements: {e}")
            embed = create_error_embed("Command Error", f"An error occurred: {str(e)}")
            await interaction.response.send_message(embed=embed, ephemeral=True)

    @bot.tree.command(name='my_rank_progress', description='See your current rank and progress towards the next rank')
    async def my_rank_progress(interaction: discord.Interaction):
        """Show user's current rank and progress to next rank"""
        try:
            from bot.utils import ENHANCED_RANK_REQUIREMENTS, get_rank_title_by_points
            from bot.rank_validator import RankValidator
            
            # Get user's current points and rank
            user_data = await leaderboard_manager.get_user_stats(interaction.guild.id, interaction.user.id)
            current_points = user_data.get('points', 0) if user_data else 0
            current_rank_title = get_rank_title_by_points(current_points, interaction.user)
            
            # Find current and next rank IDs
            member_role_ids = [role.id for role in interaction.user.roles]
            current_rank_id = None
            next_rank_id = None
            
            # Get all rank IDs sorted by points (ascending)
            sorted_ranks = sorted(ENHANCED_RANK_REQUIREMENTS.items(), key=lambda x: x[1]["points"])
            
            # Find the HIGHEST rank the user currently has (check from highest to lowest)
            for i in range(len(sorted_ranks) - 1, -1, -1):  # Start from highest rank
                rank_id, rank_data = sorted_ranks[i]
                if rank_id in member_role_ids:
                    current_rank_id = rank_id
                    # Find next rank (if any)
                    if i < len(sorted_ranks) - 1:
                        next_rank_id = sorted_ranks[i + 1][0]
                    break
            
            from bot.utils import create_info_embed
            
            embed = create_info_embed(
                "📊 Your Rank Progress",
                f"**{interaction.user.display_name}**'s current standing in the Heavenly Demon Sect"
            )
            
            embed.add_field(
                name="━━━━━━━━━ Current Status ━━━━━━━━━",
                value=(
                    f"**▸ Current Rank:** {current_rank_title}\n"
                    f"**▸ Points:** {current_points:,}\n"
                    f"**▸ Server Position:** #{user_data.get('rank', 'Unknown')}" if user_data else "**▸ Server Position:** Unranked"
                ),
                inline=False
            )
            
            if next_rank_id:
                next_rank_data = ENHANCED_RANK_REQUIREMENTS[next_rank_id]
                rank_validator = RankValidator(database)
                
                progress_summary = await rank_validator.get_rank_progress_summary(
                    interaction.user.id, interaction.guild.id, next_rank_id, member_role_ids, current_points
                )
                
                embed.add_field(
                    name="━━━━━━━━━ Next Rank Progression ━━━━━━━━━",
                    value=f"**▸ Target Rank:** {next_rank_data['name']}\n\n{progress_summary}",
                    inline=False
                )
            else:
                embed.add_field(
                    name="━━━━━━━━━ Achievement Complete ━━━━━━━━━",
                    value="**▸ Status:** You've reached the highest rank!\n\n🎆 Congratulations on mastering all cultivation levels!",
                    inline=False
                )
            
            embed.set_thumbnail(url=interaction.user.display_avatar.url)
            
            await interaction.response.send_message(embed=embed, ephemeral=True)
            
        except Exception as e:
            logger.error(f"Error in my_rank_progress: {e}")
            embed = create_error_embed("Command Error", f"An error occurred: {str(e)}")
            await interaction.response.send_message(embed=embed, ephemeral=True)