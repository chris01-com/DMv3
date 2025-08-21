# Overview

A comprehensive Discord bot that merges quest management and leaderboard functionality into one unified system. Perfect for Discord servers that want to gamify member participation through quests while maintaining real-time leaderboards.

# User Preferences

Preferred communication style: Simple, everyday language.

# System Architecture

## Core Components
- **Quest System**: Create, accept, submit, and approve quests with role requirements
- **Leaderboard System**: Real-time points tracking and rankings
- **Role Rewards**: Automatic point distribution based on Discord roles  
- **Team Quest Management**: Collaborative quest functionality
- **Bounty System**: Bounty creation and management
- **Mentor System**: Mentor-student relationships and quests
- **Welcome Automation**: Automated welcome messages and reminders
- **Multi-guild Support**: Works across multiple Discord servers

## Technical Architecture
- **Database**: PostgreSQL with asyncpg for async operations
- **Discord Interface**: discord.py 2.6.0 with slash commands
- **Web Server**: aiohttp health check server on port 5000
- **Environment**: Python-dotenv for configuration
- **Logging**: Comprehensive logging to bot.log and console

## Key Features
- Slash command interface for modern Discord UX
- Real-time leaderboard updates when points change
- Sophisticated ranking system with special roles
- Role-based permissions and access control
- Automated background tasks for notifications
- Graceful error handling and recovery

# External Dependencies

## Required Environment Variables
- `DISCORD_TOKEN`: Discord bot token for authentication
- `DATABASE_URL`: PostgreSQL connection string

## Runtime Requirements
- Python 3.11+
- PostgreSQL database (provided by Replit)
- Discord bot with proper permissions

## Installed Packages
- discord.py>=2.5.2
- asyncpg>=0.30.0  
- python-dotenv>=1.1.1
- aiohttp>=3.8.0

# Current Status

The Discord bot is running successfully with:
- ✅ Database connection established
- ✅ Health check server on port 5000
- ✅ All required packages installed
- ✅ Environment variables configured
- ✅ Starter quest requirement system implemented

## Recent Changes (August 21, 2025)

### Enhanced Mentor Stats Command (August 21, 2025)
- Completely redesigned `/mentor_stats` command with comprehensive analytics
- Added detailed student information: username, points, rank, days as student, quest progress
- Added mentor performance metrics: success rate, points generated, retention, completion rates
- Added optional parameter to view specific mentor: `/mentor_stats mentor_name: [name]`
- Shows starter quest completion status, student rankings, and mentorship duration
- Uses standard bot embeds with proper formatting and organization
- Includes overall statistics and performance comparisons across mentors

### Removed Mentor Student Limit (August 21, 2025)
- Removed the limit on how many disciples/students a mentor can accept
- Updated mentor stats display to show "(Unlimited)" capacity instead of "Full/Available" status
- Mentors can now accept unlimited students without any restrictions
- No actual enforcement was happening anyway, just misleading display information

### Starter Quest Requirement System
- Added validation to prevent users from accepting quests until they complete assigned starter quests
- Only applies to users who got starter quests automatically assigned through welcome automation
- Users without assigned starter quests can accept any quest freely (existing members, admins, etc.)
- Users with assigned starters must complete them before accessing other quests
- Clear error messages guide users to complete missing starter quests
- Implementation checks `welcome_automation` table to determine if validation applies

### Enhanced Rank Requirements System
- Completely redesigned `/get_rank` command with multi-layered requirements
- Fixed hierarchy: Primordial Demon (2000 pts) → Divine Demon (1500 pts) → Ancient Demon (1250 pts)
- Added previous rank progression requirements (must have lower rank first)
- Added quest completion requirements based on difficulty (Easy > Normal > Medium > Hard > Impossible)
- Added diverse additional requirements: mentorship, team quests, bounties
- Created comprehensive rank validation system with detailed progress tracking
- Added new commands: `/check_rank_requirements` and `/my_rank_progress`
- Top ranks require: mentorship (leadership), team quests (collaboration), bounties (achievement)