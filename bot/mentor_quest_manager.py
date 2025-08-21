import discord
from discord import app_commands
from discord.ext import commands
import logging
from datetime import datetime
from typing import Optional, List, Dict, Any
from bot.utils import create_success_embed, create_error_embed, create_info_embed
from bot.sql_database import SQLDatabase

logger = logging.getLogger(__name__)

class MentorQuestManager:
    """Manages mentor-specific quest system with separate database tables"""
    
    def __init__(self, database: SQLDatabase):
        self.database = database
        
    async def initialize_mentor_quest_tables(self):
        """Create mentor quest management database tables"""
        try:
            async with self.database.pool.acquire() as conn:
                # Create mentor quests table (separate from regular quests)
                await conn.execute('''
                    CREATE TABLE IF NOT EXISTS mentor_quests (
                        quest_id VARCHAR(255) PRIMARY KEY,
                        title VARCHAR(500) NOT NULL,
                        description TEXT NOT NULL,
                        mentor_id BIGINT NOT NULL,
                        student_id BIGINT NOT NULL,
                        guild_id BIGINT NOT NULL,
                        requirements TEXT DEFAULT '',
                        reward TEXT DEFAULT '',
                        rank VARCHAR(50) DEFAULT 'Starter',
                        category VARCHAR(50) DEFAULT 'Mentorship',
                        status VARCHAR(50) DEFAULT 'available',
                        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                        required_role_ids BIGINT[] DEFAULT ARRAY[]::BIGINT[]
                    )
                ''')
                
                # Create mentor quest progress table (separate from regular quest progress)
                await conn.execute('''
                    CREATE TABLE IF NOT EXISTS mentor_quest_progress (
                        quest_id VARCHAR(255) NOT NULL,
                        student_id BIGINT NOT NULL,
                        mentor_id BIGINT NOT NULL,
                        guild_id BIGINT NOT NULL,
                        status VARCHAR(50) NOT NULL,
                        accepted_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                        submitted_at TIMESTAMP,
                        approved_at TIMESTAMP,
                        proof_text TEXT DEFAULT '',
                        proof_image_urls TEXT[] DEFAULT ARRAY[]::TEXT[],
                        approval_status VARCHAR(50) DEFAULT '',
                        channel_id BIGINT,
                        PRIMARY KEY (quest_id, student_id)
                    )
                ''')
                
                logger.info("✅ Mentor quest tables created successfully")
                
        except Exception as e:
            logger.error(f"❌ Error creating mentor quest tables: {e}")
            
    async def create_mentor_quest(self, quest_id: str, title: str, description: str, 
                                mentor_id: int, student_id: int, guild_id: int,
                                requirements: str = "", reward: str = "", 
                                rank: str = "Starter", category: str = "Mentorship",
                                required_role_ids: List[int] = None) -> bool:
        """Create a new mentor quest"""
        try:
            if required_role_ids is None:
                required_role_ids = []
                
            async with self.database.pool.acquire() as conn:
                await conn.execute('''
                    INSERT INTO mentor_quests 
                    (quest_id, title, description, creator_id, disciple_id, guild_id, 
                     requirements, reward, rank, category, status, required_role_ids, mentor_id, student_id)
                    VALUES ($1, $2, $3, $4, $5, $6, $7, $8, $9, $10, $11, $12, $13, $14)
                ''', quest_id, title, description, mentor_id, student_id, guild_id,
                     requirements, reward, rank, category, 'available', required_role_ids, mentor_id, student_id)
                
                logger.info(f"✅ Created mentor quest {quest_id} by mentor {mentor_id} for student {student_id}")
                return True
                
        except Exception as e:
            logger.error(f"❌ Error creating mentor quest: {e}")
            return False
    
    async def get_mentor_quest(self, quest_id: str) -> Optional[Dict]:
        """Get mentor quest details"""
        try:
            async with self.database.pool.acquire() as conn:
                result = await conn.fetchrow('''
                    SELECT * FROM mentor_quests WHERE quest_id = $1
                ''', quest_id)
                
                if result:
                    return dict(result)
                return None
                
        except Exception as e:
            logger.error(f"❌ Error getting mentor quest {quest_id}: {e}")
            return None
    
    async def get_mentor_quests_for_student(self, student_id: int, guild_id: int) -> List[Dict]:
        """Get all mentor quests for a specific student"""
        try:
            async with self.database.pool.acquire() as conn:
                results = await conn.fetch('''
                    SELECT * FROM mentor_quests 
                    WHERE student_id = $1 AND guild_id = $2
                    ORDER BY created_at DESC
                ''', student_id, guild_id)
                
                return [dict(result) for result in results]
                
        except Exception as e:
            logger.error(f"❌ Error getting mentor quests for student {student_id}: {e}")
            return []
    
    async def get_mentor_quests_by_mentor(self, mentor_id: int, guild_id: int) -> List[Dict]:
        """Get all mentor quests created by a specific mentor"""
        try:
            async with self.database.pool.acquire() as conn:
                results = await conn.fetch('''
                    SELECT * FROM mentor_quests 
                    WHERE mentor_id = $1 AND guild_id = $2
                    ORDER BY created_at DESC
                ''', mentor_id, guild_id)
                
                return [dict(result) for result in results]
                
        except Exception as e:
            logger.error(f"❌ Error getting mentor quests by mentor {mentor_id}: {e}")
            return []
    
    async def submit_mentor_quest(self, quest_id: str, student_id: int, 
                                proof_text: str, proof_image_urls: List[str] = None,
                                channel_id: int = None) -> bool:
        """Submit a mentor quest for approval"""
        try:
            if proof_image_urls is None:
                proof_image_urls = []
                
            async with self.database.pool.acquire() as conn:
                # Check if quest exists and belongs to this student
                quest = await conn.fetchrow('''
                    SELECT * FROM mentor_quests 
                    WHERE quest_id = $1 AND student_id = $2
                ''', quest_id, student_id)
                
                if not quest:
                    logger.error(f"❌ Mentor quest {quest_id} not found for student {student_id}")
                    return False
                
                # Insert or update progress record
                await conn.execute('''
                    INSERT INTO mentor_quest_progress 
                    (quest_id, user_id, guild_id, mentor_id, status, submitted_at, 
                     proof_text, proof_image_urls, channel_id, student_id)
                    VALUES ($1, $2, $3, $4, 'submitted', $5, $6, $7, $8, $9)
                ''', quest_id, student_id, quest['guild_id'], quest['mentor_id'],
                     datetime.now(), proof_text, proof_image_urls, channel_id, student_id)
                
                logger.info(f"✅ Student {student_id} submitted mentor quest {quest_id}")
                return True
                
        except Exception as e:
            logger.error(f"❌ Error submitting mentor quest: {e}")
            return False
    
    async def approve_mentor_quest(self, quest_id: str, student_id: int, 
                                 mentor_id: int, approved: bool = True,
                                 approval_notes: str = "") -> bool:
        """Approve or reject a mentor quest submission"""
        try:
            status = "approved" if approved else "rejected"
            
            async with self.database.pool.acquire() as conn:
                # Update progress record
                await conn.execute('''
                    UPDATE mentor_quest_progress 
                    SET status = $1, approved_at = $2, approval_status = $3
                    WHERE quest_id = $4 AND student_id = $5 AND mentor_id = $6
                ''', status, datetime.now(), approval_notes, quest_id, student_id, mentor_id)
                
                logger.info(f"✅ Mentor {mentor_id} {status} quest {quest_id} for student {student_id}")
                return True
                
        except Exception as e:
            logger.error(f"❌ Error approving mentor quest: {e}")
            return False
    
    async def get_mentor_quest_progress(self, quest_id: str, student_id: int) -> Optional[Dict]:
        """Get mentor quest progress for a specific student"""
        try:
            async with self.database.pool.acquire() as conn:
                result = await conn.fetchrow('''
                    SELECT * FROM mentor_quest_progress 
                    WHERE quest_id = $1 AND student_id = $2
                ''', quest_id, student_id)
                
                if result:
                    return dict(result)
                return None
                
        except Exception as e:
            logger.error(f"❌ Error getting mentor quest progress: {e}")
            return None
    
    async def get_pending_mentor_submissions(self, mentor_id: int, guild_id: int) -> List[Dict]:
        """Get all pending mentor quest submissions for a mentor"""
        try:
            async with self.database.pool.acquire() as conn:
                results = await conn.fetch('''
                    SELECT mqp.*, mq.title, mq.description, mq.reward
                    FROM mentor_quest_progress mqp
                    JOIN mentor_quests mq ON mqp.quest_id = mq.quest_id
                    WHERE mqp.mentor_id = $1 AND mqp.guild_id = $2 
                    AND mqp.status = 'submitted'
                    ORDER BY mqp.submitted_at DESC
                ''', mentor_id, guild_id)
                
                return [dict(result) for result in results]
                
        except Exception as e:
            logger.error(f"❌ Error getting pending mentor submissions: {e}")
            return []
    
    async def get_student_mentor_relationship(self, student_id: int, guild_id: int) -> Optional[Dict]:
        """Get mentor-student relationship information"""
        try:
            async with self.database.pool.acquire() as conn:
                result = await conn.fetchrow('''
                    SELECT mentor_id, user_id as student_id, join_date, 
                           quest_1_completed, quest_2_completed, 
                           new_disciple_role_awarded, mentor_channel_id
                    FROM welcome_automation 
                    WHERE user_id = $1 AND guild_id = $2
                ''', student_id, guild_id)
                
                if result:
                    return dict(result)
                return None
                
        except Exception as e:
            logger.error(f"❌ Error getting student mentor relationship: {e}")
            return None

    async def remove_starter_quests(self, student_id: int, guild_id: int) -> bool:
        """Remove starter quests from regular quest system when student chooses mentor"""
        try:
            async with self.database.pool.acquire() as conn:
                # Get starter quest IDs for this student
                starter_quest_ids = ['starter1', 'starter2', 'starter3', 'starter4']
                
                # Remove from quest_progress table
                for quest_id in starter_quest_ids:
                    await conn.execute('''
                        DELETE FROM quest_progress 
                        WHERE quest_id = $1 AND user_id = $2 AND guild_id = $3
                    ''', quest_id, student_id, guild_id)
                
                logger.info(f"✅ Removed starter quests for student {student_id} who chose mentor")
                return True
                
        except Exception as e:
            logger.error(f"❌ Error removing starter quests: {e}")
            return False