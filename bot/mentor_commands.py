import discord
from discord import app_commands
from discord.ext import commands
import logging
import uuid
from datetime import datetime
from typing import Optional, List
from bot.utils import create_success_embed, create_error_embed, create_info_embed
# from bot.permissions import has_mentor_permissions, get_user_permissions
from bot.mentor_quest_manager import MentorQuestManager

logger = logging.getLogger(__name__)

class MentorCommands(commands.Cog):
    """Mentor-specific slash commands for quest management"""
    
    def __init__(self, bot, database: object, mentor_quest_manager: MentorQuestManager):
        self.bot = bot
        self.database = database
        self.mentor_quest_manager = mentor_quest_manager
    
    async def is_mentor(self, user_id: int, guild_id: int) -> bool:
        """Check if user is a registered mentor"""
        try:
            async with self.database.pool.acquire() as conn:
                result = await conn.fetchval('''
                    SELECT COUNT(*) FROM mentors 
                    WHERE user_id = $1 AND guild_id = $2 AND is_active = TRUE
                ''', user_id, guild_id)
                return result > 0
        except Exception as e:
            logger.error(f"❌ Error checking mentor status: {e}")
            return False
    
    async def get_mentor_students(self, mentor_id: int, guild_id: int) -> List[dict]:
        """Get all students assigned to this mentor"""
        try:
            async with self.database.pool.acquire() as conn:
                results = await conn.fetch('''
                    SELECT user_id, join_date, quest_1_completed, quest_2_completed,
                           new_disciple_role_awarded
                    FROM welcome_automation 
                    WHERE mentor_id = $1 AND guild_id = $2
                    ORDER BY join_date DESC
                ''', mentor_id, guild_id)
                return [dict(result) for result in results]
        except Exception as e:
            logger.error(f"❌ Error getting mentor students: {e}")
            return []

    @app_commands.command(name="add_game", description="Add a new cultivation game option for mentor selection (Admin only)")
    @app_commands.describe(
        game_key="Unique identifier for the game (lowercase, no spaces)",
        game_name="Display name for the game",
        emoji="Emoji to represent the game"
    )
    async def add_game(
        self,
        interaction: discord.Interaction,
        game_key: str,
        game_name: str,
        emoji: str
    ):
        """Add a new game option for mentor selection"""
        try:
            # Check admin permissions
            if not interaction.user.guild_permissions.administrator:
                await interaction.response.send_message("❌ You need administrator permissions to use this command.", ephemeral=True)
                return

            # Validate input
            if len(game_key) > 50 or len(game_name) > 100 or len(emoji) > 10:
                await interaction.response.send_message("❌ Input too long. Keep game_key under 50 chars, game_name under 100 chars, and emoji under 10 chars.", ephemeral=True)
                return

            if game_key == "none":
                await interaction.response.send_message("❌ Cannot use 'none' as a game key - it's reserved.", ephemeral=True)
                return

            # Create table if it doesn't exist
            async with self.database.pool.acquire() as conn:
                await conn.execute('''
                    CREATE TABLE IF NOT EXISTS mentor_games (
                        guild_id BIGINT NOT NULL,
                        game_key VARCHAR(50) NOT NULL,
                        game_name VARCHAR(100) NOT NULL,
                        emoji VARCHAR(10) NOT NULL,
                        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                        PRIMARY KEY (guild_id, game_key)
                    )
                ''')

                # Check if game already exists
                existing = await conn.fetchval('''
                    SELECT COUNT(*) FROM mentor_games 
                    WHERE guild_id = $1 AND game_key = $2
                ''', interaction.guild.id, game_key)

                if existing > 0:
                    await interaction.response.send_message(f"❌ Game '{game_key}' already exists.", ephemeral=True)
                    return

                # Add new game
                await conn.execute('''
                    INSERT INTO mentor_games (guild_id, game_key, game_name, emoji)
                    VALUES ($1, $2, $3, $4)
                ''', interaction.guild.id, game_key, game_name, emoji)

            embed = create_success_embed(
                "New Cultivation Path Added!",
                f"Successfully added new game option:",
                f"**{emoji} {game_name}** (Key: `{game_key}`)\n\nThis will be available in the mentor selection dropdown for new members."
            )
            await interaction.response.send_message(embed=embed, ephemeral=True)
            logger.info(f"✅ Added new game: {game_key} - {game_name} to guild {interaction.guild.id}")

        except Exception as e:
            logger.error(f"❌ Error adding game: {e}")
            await interaction.response.send_message("❌ An error occurred while adding the game.", ephemeral=True)

    @app_commands.command(name="remove_game", description="Remove a cultivation game option from mentor selection (Admin only)")
    @app_commands.describe(game_key="The game key to remove")
    async def remove_game(
        self,
        interaction: discord.Interaction,
        game_key: str
    ):
        """Remove a game option from mentor selection"""
        try:
            # Check admin permissions
            if not interaction.user.guild_permissions.administrator:
                await interaction.response.send_message("❌ You need administrator permissions to use this command.", ephemeral=True)
                return

            if game_key == "none":
                await interaction.response.send_message("❌ Cannot remove the 'none' option - it's required for solo cultivation.", ephemeral=True)
                return

            # Check if game exists and remove it
            async with self.database.pool.acquire() as conn:
                # Get game info before deletion
                game_info = await conn.fetchrow('''
                    SELECT game_name, emoji FROM mentor_games 
                    WHERE guild_id = $1 AND game_key = $2
                ''', interaction.guild.id, game_key)

                if not game_info:
                    await interaction.response.send_message(f"❌ Game '{game_key}' not found.", ephemeral=True)
                    return

                # Remove the game
                await conn.execute('''
                    DELETE FROM mentor_games 
                    WHERE guild_id = $1 AND game_key = $2
                ''', interaction.guild.id, game_key)

            embed = create_success_embed(
                "Cultivation Path Removed!",
                f"Successfully removed game option:",
                f"**{game_info['emoji']} {game_info['game_name']}** (Key: `{game_key}`)\n\nThis option will no longer appear in the mentor selection dropdown."
            )
            await interaction.response.send_message(embed=embed, ephemeral=True)
            logger.info(f"✅ Removed game: {game_key} - {game_info['game_name']} from guild {interaction.guild.id}")

        except Exception as e:
            logger.error(f"❌ Error removing game: {e}")
            await interaction.response.send_message("❌ An error occurred while removing the game.", ephemeral=True)

    @app_commands.command(name="give_quest", description="Create a personalized quest for your student (Mentors only)")
    @app_commands.describe(
        student="The student to assign this quest to",
        title="Quest title (max 100 characters)",
        description="Detailed quest description",
        requirements="What the student needs to do",
        reward="Points and rewards for completion",
        rank="Quest difficulty level",
        category="Quest category"
    )
    async def give_quest(
        self,
        interaction: discord.Interaction,
        student: discord.Member,
        title: str,
        description: str,
        requirements: str = "",
        reward: str = "",
        rank: str = "Starter",
        category: str = "Mentorship"
    ):
        """Create a personalized quest for a student"""
        try:
            # Check if user is a mentor
            if not await self.is_mentor(interaction.user.id, interaction.guild.id):
                embed = create_error_embed(
                    "Access Denied",
                    "Only registered mentors can create student quests",
                    "Contact an administrator to become a mentor."
                )
                await interaction.response.send_message(embed=embed, ephemeral=True)
                return
            
            # Check if student is assigned to this mentor
            async with self.database.pool.acquire() as conn:
                mentor_relationship = await conn.fetchrow('''
                    SELECT mentor_id FROM welcome_automation 
                    WHERE user_id = $1 AND guild_id = $2
                ''', student.id, interaction.guild.id)
                
                if not mentor_relationship or mentor_relationship['mentor_id'] != interaction.user.id:
                    embed = create_error_embed(
                        "Invalid Student Assignment",
                        f"{student.display_name} is not your assigned student",
                        "You can only create quests for students assigned to you."
                    )
                    await interaction.response.send_message(embed=embed, ephemeral=True)
                    return
            
            # Generate unique quest ID
            quest_id = f"mentor_{uuid.uuid4().hex[:8]}"
            
            # Validate inputs
            if len(title) > 100:
                title = title[:100]
            
            # Create the mentor quest
            success = await self.mentor_quest_manager.create_mentor_quest(
                quest_id=quest_id,
                title=title,
                description=description,
                mentor_id=interaction.user.id,
                student_id=student.id,
                guild_id=interaction.guild.id,
                requirements=requirements,
                reward=reward,
                rank=rank,
                category=category
            )
            
            if not success:
                embed = create_error_embed(
                    "Quest Creation Failed",
                    "Failed to create the mentor quest",
                    "Please try again or contact an administrator."
                )
                await interaction.response.send_message(embed=embed, ephemeral=True)
                return
            
            # Create success embed
            embed = create_success_embed(
                "Mentor Quest Created Successfully!",
                f"Quest assigned to **{student.display_name}**",
                "Your student has been notified and can now work on this quest."
            )
            
            embed.add_field(
                name="━━━━━━━━━ Quest Details ━━━━━━━━━",
                value=(
                    f"**▸ Quest ID:** `{quest_id}`\n"
                    f"**▸ Title:** {title}\n"
                    f"**▸ Student:** {student.mention}\n"
                    f"**▸ Rank:** {rank}\n"
                    f"**▸ Category:** {category}\n"
                    f"**▸ Reward:** {reward or 'Not specified'}"
                ),
                inline=False
            )
            
            embed.add_field(
                name="━━━━━━━━━ Description ━━━━━━━━━",
                value=description[:1024],  # Discord field limit
                inline=False
            )
            
            if requirements:
                embed.add_field(
                    name="━━━━━━━━━ Requirements ━━━━━━━━━",
                    value=requirements[:1024],
                    inline=False
                )
            
            await interaction.response.send_message(embed=embed)
            
            # Notify student via DM
            await self._notify_student_of_new_quest(student, interaction.user, quest_id, title, description, requirements, reward)
            
            logger.info(f"✅ Mentor {interaction.user.display_name} created quest {quest_id} for student {student.display_name}")
            
        except Exception as e:
            logger.error(f"❌ Error in give_quest command: {e}")
            embed = create_error_embed(
                "Command Error",
                "An error occurred while creating the quest",
                "Please try again or contact support."
            )
            await interaction.response.send_message(embed=embed, ephemeral=True)
    
    @app_commands.command(name="submit_starter", description="Submit proof for a mentor quest (Students only)")
    @app_commands.describe(
        quest_id="The mentor quest ID to submit",
        proof="Proof of quest completion (text)",
        proof_image="Optional image proof"
    )
    async def submit_starter(
        self,
        interaction: discord.Interaction,
        quest_id: str,
        proof: str,
        proof_image: Optional[discord.Attachment] = None
    ):
        """Submit proof for a mentor quest"""
        try:
            # Get the mentor quest
            quest = await self.mentor_quest_manager.get_mentor_quest(quest_id)
            if not quest:
                embed = create_error_embed(
                    "Quest Not Found",
                    f"Mentor quest `{quest_id}` does not exist",
                    "Please check the quest ID and try again."
                )
                await interaction.response.send_message(embed=embed, ephemeral=True)
                return
            
            # Check if this quest belongs to the user
            if quest['student_id'] != interaction.user.id:
                embed = create_error_embed(
                    "Access Denied",
                    "This quest is not assigned to you",
                    "You can only submit quests assigned to you by your mentor."
                )
                await interaction.response.send_message(embed=embed, ephemeral=True)
                return
            
            # Handle image proof
            proof_image_urls = []
            if proof_image:
                if proof_image.content_type and proof_image.content_type.startswith('image/'):
                    proof_image_urls.append(proof_image.url)
                else:
                    embed = create_error_embed(
                        "Invalid File Type",
                        "Only image files are accepted as proof",
                        "Please attach a valid image file."
                    )
                    await interaction.response.send_message(embed=embed, ephemeral=True)
                    return
            
            # Submit the quest
            success = await self.mentor_quest_manager.submit_mentor_quest(
                quest_id=quest_id,
                student_id=interaction.user.id,
                proof_text=proof,
                proof_image_urls=proof_image_urls,
                channel_id=interaction.channel.id
            )
            
            if not success:
                embed = create_error_embed(
                    "Submission Failed",
                    "Failed to submit the mentor quest",
                    "Please try again or contact your mentor."
                )
                await interaction.response.send_message(embed=embed, ephemeral=True)
                return
            
            # Create success embed
            embed = create_success_embed(
                "Mentor Quest Submitted!",
                f"Quest `{quest_id}` submitted for approval",
                "Your mentor has been notified and will review your submission."
            )
            
            embed.add_field(
                name="━━━━━━━━━ Submission Details ━━━━━━━━━",
                value=(
                    f"**▸ Quest:** {quest['title']}\n"
                    f"**▸ Quest ID:** `{quest_id}`\n"
                    f"**▸ Submitted:** {datetime.now().strftime('%Y-%m-%d %H:%M')}\n"
                    f"**▸ Proof Images:** {len(proof_image_urls)} attached\n"
                    f"**▸ Status:** Awaiting mentor approval"
                ),
                inline=False
            )
            
            embed.add_field(
                name="━━━━━━━━━ Your Proof ━━━━━━━━━",
                value=proof[:1024],
                inline=False
            )
            
            if proof_image_urls:
                embed.set_image(url=proof_image_urls[0])
            
            await interaction.response.send_message(embed=embed)
            
            # Notify mentor
            mentor = interaction.guild.get_member(quest['mentor_id'])
            if mentor:
                await self._notify_mentor_of_submission(mentor, interaction.user, quest, proof, proof_image_urls)
            
            logger.info(f"✅ Student {interaction.user.display_name} submitted mentor quest {quest_id}")
            
        except Exception as e:
            logger.error(f"❌ Error in submit_starter command: {e}")
            embed = create_error_embed(
                "Command Error",
                "An error occurred while submitting the quest",
                "Please try again or contact your mentor."
            )
            await interaction.response.send_message(embed=embed, ephemeral=True)

    @app_commands.command(name="approve_starter_quest", description="Approve or reject student quest submissions (Mentors only)")
    @app_commands.describe(
        quest_id="The mentor quest ID to approve/reject",
        student="The student who submitted the quest",
        approved="Whether to approve (True) or reject (False) the submission",
        notes="Optional approval/rejection notes"
    )
    async def approve_starter_quest(
        self,
        interaction: discord.Interaction,
        quest_id: str,
        student: discord.Member,
        approved: bool,
        notes: str = ""
    ):
        """Approve or reject a student's mentor quest submission"""
        try:
            # Check if user is a mentor
            if not await self.is_mentor(interaction.user.id, interaction.guild.id):
                embed = create_error_embed(
                    "Access Denied",
                    "Only registered mentors can approve quest submissions",
                    "Contact an administrator if you believe this is an error."
                )
                await interaction.response.send_message(embed=embed, ephemeral=True)
                return
            
            # Get the mentor quest
            quest = await self.mentor_quest_manager.get_mentor_quest(quest_id)
            if not quest:
                embed = create_error_embed(
                    "Quest Not Found",
                    f"Mentor quest `{quest_id}` does not exist",
                    "Please check the quest ID and try again."
                )
                await interaction.response.send_message(embed=embed, ephemeral=True)
                return
            
            # Check if this is the mentor's quest
            if quest['mentor_id'] != interaction.user.id:
                embed = create_error_embed(
                    "Access Denied",
                    "You can only approve quests you created",
                    "This quest belongs to another mentor."
                )
                await interaction.response.send_message(embed=embed, ephemeral=True)
                return
            
            # Check if quest is for the specified student
            if quest['student_id'] != student.id:
                embed = create_error_embed(
                    "Invalid Student",
                    f"Quest `{quest_id}` is not assigned to {student.display_name}",
                    "Please verify the correct student and quest ID."
                )
                await interaction.response.send_message(embed=embed, ephemeral=True)
                return
            
            # Approve or reject the quest
            success = await self.mentor_quest_manager.approve_mentor_quest(
                quest_id=quest_id,
                student_id=student.id,
                mentor_id=interaction.user.id,
                approved=approved,
                approval_notes=notes
            )
            
            if not success:
                embed = create_error_embed(
                    "Approval Failed",
                    "Failed to process the quest approval",
                    "Please try again or contact an administrator."
                )
                await interaction.response.send_message(embed=embed, ephemeral=True)
                return
            
            # Create success embed
            status = "Approved" if approved else "Rejected"
            embed_func = create_success_embed if approved else create_error_embed
            
            embed = embed_func(
                f"Quest {status}!",
                f"Quest `{quest_id}` has been {status.lower()}",
                f"Student {student.display_name} has been notified of your decision."
            )
            
            embed.add_field(
                name="━━━━━━━━━ Approval Details ━━━━━━━━━",
                value=(
                    f"**▸ Quest:** {quest['title']}\n"
                    f"**▸ Student:** {student.mention}\n"
                    f"**▸ Decision:** {status}\n"
                    f"**▸ Reviewed:** {datetime.now().strftime('%Y-%m-%d %H:%M')}\n"
                    f"**▸ Mentor:** {interaction.user.mention}"
                ),
                inline=False
            )
            
            if notes:
                embed.add_field(
                    name="━━━━━━━━━ Review Notes ━━━━━━━━━",
                    value=notes[:1024],
                    inline=False
                )
            
            await interaction.response.send_message(embed=embed)
            
            # Notify student of approval/rejection
            await self._notify_student_of_approval(student, interaction.user, quest, approved, notes)
            
            # If approved, award points (could be implemented later)
            if approved and quest['reward']:
                # TODO: Implement point awarding system for mentor quests
                pass
            
            logger.info(f"✅ Mentor {interaction.user.display_name} {status.lower()} quest {quest_id} for {student.display_name}")
            
        except Exception as e:
            logger.error(f"❌ Error in approve_starter_quest command: {e}")
            embed = create_error_embed(
                "Command Error",
                "An error occurred while processing the approval",
                "Please try again or contact support."
            )
            await interaction.response.send_message(embed=embed, ephemeral=True)

    async def _notify_student_of_new_quest(self, student: discord.Member, mentor: discord.Member, 
                                         quest_id: str, title: str, description: str, 
                                         requirements: str, reward: str):
        """Notify student of new quest assignment"""
        try:
            embed = create_info_embed(
                "New Quest from Your Mentor!",
                f"**{mentor.display_name}** has assigned you a new quest",
                f"Use `/submit_starter quest_id:{quest_id}` to submit your completion proof."
            )
            
            embed.add_field(
                name="━━━━━━━━━ Quest Information ━━━━━━━━━",
                value=(
                    f"**▸ Title:** {title}\n"
                    f"**▸ Quest ID:** `{quest_id}`\n"
                    f"**▸ Mentor:** {mentor.mention}\n"
                    f"**▸ Reward:** {reward or 'Ask your mentor'}"
                ),
                inline=False
            )
            
            embed.add_field(
                name="━━━━━━━━━ Description ━━━━━━━━━",
                value=description[:1024],
                inline=False
            )
            
            if requirements:
                embed.add_field(
                    name="━━━━━━━━━ Requirements ━━━━━━━━━",
                    value=requirements[:1024],
                    inline=False
                )
            
            await student.send(embed=embed)
            logger.info(f"✅ Notified student {student.display_name} of new quest {quest_id}")
            
        except discord.Forbidden:
            logger.warning(f"⚠️ Could not DM student {student.display_name} - DMs disabled")
        except Exception as e:
            logger.error(f"❌ Error notifying student of new quest: {e}")

    async def _notify_mentor_of_submission(self, mentor: discord.Member, student: discord.Member,
                                         quest: dict, proof: str, proof_image_urls: List[str]):
        """Notify mentor of quest submission"""
        try:
            embed = create_info_embed(
                "Quest Submission Received!",
                f"**{student.display_name}** has submitted a quest for your review",
                f"Use `/approve_starter_quest quest_id:{quest['quest_id']} student:{student.display_name}` to approve or reject."
            )
            
            embed.add_field(
                name="━━━━━━━━━ Submission Details ━━━━━━━━━",
                value=(
                    f"**▸ Quest:** {quest['title']}\n"
                    f"**▸ Quest ID:** `{quest['quest_id']}`\n"
                    f"**▸ Student:** {student.mention}\n"
                    f"**▸ Submitted:** {datetime.now().strftime('%Y-%m-%d %H:%M')}\n"
                    f"**▸ Images:** {len(proof_image_urls)} attached"
                ),
                inline=False
            )
            
            embed.add_field(
                name="━━━━━━━━━ Student's Proof ━━━━━━━━━",
                value=proof[:1024],
                inline=False
            )
            
            if proof_image_urls:
                embed.set_image(url=proof_image_urls[0])
            
            await mentor.send(embed=embed)
            logger.info(f"✅ Notified mentor {mentor.display_name} of submission from {student.display_name}")
            
        except discord.Forbidden:
            logger.warning(f"⚠️ Could not DM mentor {mentor.display_name} - DMs disabled")
        except Exception as e:
            logger.error(f"❌ Error notifying mentor of submission: {e}")

    async def _notify_student_of_approval(self, student: discord.Member, mentor: discord.Member,
                                        quest: dict, approved: bool, notes: str):
        """Notify student of quest approval/rejection"""
        try:
            status = "Approved" if approved else "Rejected"
            embed_func = create_success_embed if approved else create_error_embed
            
            embed = embed_func(
                f"Quest {status}!",
                f"Your mentor has {status.lower()} your quest submission",
                f"Quest: {quest['title']}"
            )
            
            embed.add_field(
                name="━━━━━━━━━ Review Details ━━━━━━━━━",
                value=(
                    f"**▸ Quest:** {quest['title']}\n"
                    f"**▸ Quest ID:** `{quest['quest_id']}`\n"
                    f"**▸ Mentor:** {mentor.mention}\n"
                    f"**▸ Decision:** {status}\n"
                    f"**▸ Reviewed:** {datetime.now().strftime('%Y-%m-%d %H:%M')}"
                ),
                inline=False
            )
            
            if notes:
                embed.add_field(
                    name="━━━━━━━━━ Mentor's Notes ━━━━━━━━━",
                    value=notes[:1024],
                    inline=False
                )
            
            if approved:
                embed.add_field(
                    name="━━━━━━━━━ Congratulations! ━━━━━━━━━",
                    value="You have successfully completed this mentor quest. Continue training with your mentor to advance in the sect!",
                    inline=False
                )
            else:
                embed.add_field(
                    name="━━━━━━━━━ Next Steps ━━━━━━━━━",
                    value="Review your mentor's feedback and try again. You can resubmit once you've addressed their concerns.",
                    inline=False
                )
            
            await student.send(embed=embed)
            logger.info(f"✅ Notified student {student.display_name} of {status.lower()} for quest {quest['quest_id']}")
            
        except discord.Forbidden:
            logger.warning(f"⚠️ Could not DM student {student.display_name} - DMs disabled")
        except Exception as e:
            logger.error(f"❌ Error notifying student of approval: {e}")

async def setup(bot):
    """Setup function for the cog"""
    pass  # This will be handled by the main bot