
# Heavenly Demon Sect Discord Bot

A comprehensive Discord bot designed for the Heavenly Demon Sect server, featuring an advanced quest system, leaderboards, mentor-student relationships, bounties, and role management. This bot gamifies server participation through cultivation-themed quests and automatic rank progression.

## 🌟 Key Features

### 📜 Quest System
- **Quest Creation & Management**: Admins can create quests with custom requirements, rewards, and difficulty levels
- **Quest Workflow**: Complete quest lifecycle from creation → acceptance → submission → approval
- **Team Quests**: Collaborative quests requiring multiple members to work together
- **Mentor Quests**: Personalized quests assigned by mentors to their students
- **Role Requirements**: Quests can require specific Discord roles to accept
- **Proof Submission**: Support for text descriptions and up to 20 image attachments
- **Auto Point Awards**: Automatic point extraction from quest rewards

### 🏆 Leaderboard & Ranking System
- **Real-time Leaderboards**: Interactive pagination with auto-refresh functionality
- **Rank Progression**: Automatic rank calculation based on contribution points
- **Personal Statistics**: Track individual quest completion rates and performance
- **Guild Statistics**: Server-wide statistics and total points tracking
- **Role-Based Ranks**: Complex ranking system with point requirements and role prerequisites

### 👨‍🏫 Mentor System
- **Mentor Assignment**: New members are automatically assigned mentors based on game specialization
- **Welcome Automation**: Automated onboarding process with starter quests
- **Mentor Channels**: Dedicated private channels for mentor-student communication
- **Game Specializations**: Customizable cultivation paths (e.g., Murim, Soul Cultivation, etc.)
- **Student Progress Tracking**: Monitor completion of welcome quests and role advancement

### 🎯 Bounty System
- **Community Bounties**: Members can post bounties for others to complete
- **Bounty Management**: Full lifecycle management (create → claim → submit → approve)
- **Multiple Completions**: Bounties can be completed up to 2 times before auto-deletion
- **Custom Rewards**: Flexible reward system with automatic 50-point bonus
- **Image Support**: Multiple image attachments for bounty proof

### ⚔️ Role & Permission Management
- **Automatic Role Assignment**: Point-based role progression
- **Rank Requests**: Members can request promotions with validation
- **Role Points Distribution**: Mass point distribution to role members
- **Permission System**: Granular permissions for different command categories

### 🎮 Team Features
- **Team Quest Creation**: Multi-member collaborative quests
- **Team Management**: Join, leave, and view team status
- **Team Auto-Disbanding**: Automatic cleanup after quest completion
- **Team Statistics**: Track team performance and member contributions

## 🎯 Cultivation Ranks & Point Requirements

### Point-Based Ranks
- **Lower Demon**: 100+ points (with role requirement)
- **Upper Demon**: 200+ points (with role requirement)
- **Great Demon**: 350+ points (with role requirement)
- **True Demon**: 500+ points (with role requirement)
- **Arch Demon**: 750+ points (with role requirement)
- **Ancient Demon**: 1250+ points (with role requirement)
- **Divine Demon**: 1500+ points (with role requirement)
- **Primordial Demon**: 2000+ points (with role requirement)

## 📋 Essential Commands

### 🔧 Admin Setup Commands
- `/setup_channels` - Configure all bot channels (quest list, submissions, approvals, etc.)
- `/add_mentor user game_specialization` - Add a mentor to the welcome system
- `/remove_mentor user` - Remove a mentor from the system
- `/list_mentors` - View all active mentors
- `/add_game game_key game_name emoji` - Add new cultivation specialization
- `/remove_game game_key` - Remove a cultivation specialization

### 📜 Quest Commands
- `/create_quest title description [options]` - Create a new quest
- `/list_quests [filters]` - Browse available quests
- `/accept_quest quest_id` - Accept a quest
- `/submit_quest quest_id proof [images]` - Submit quest completion proof
- `/approve_quest quest_id user [points]` - Approve a quest submission (Admin)
- `/reject_quest quest_id user reason` - Reject a quest submission (Admin)
- `/my_quests` - View your personal quest progress
- `/quest_info quest_id` - Get detailed quest information
- `/pendingapproval` - View all pending quest approvals (Admin)

### 👥 Team Quest Commands
- `/join_team quest_id` - Join a team quest
- `/leave_team quest_id` - Leave a team quest
- `/team_status quest_id` - Check team information
- `/my_teams` - View all teams you're part of
- `/available_teams` - Browse teams looking for members

### 🎯 Bounty Commands
- `/create_bounty title description target_username reward [images]` - Create a bounty
- `/list_bounties [status]` - Browse bounties
- `/claim_bounty bounty_id` - Claim a bounty
- `/submit_bounty bounty_id proof [images]` - Submit bounty completion
- `/approve_bounty bounty_id` - Approve bounty (Creator only)
- `/cancel_bounty bounty_id` - Cancel your bounty
- `/my_bounties` - View your created and claimed bounties

### 🏆 Leaderboard & Stats Commands
- `/leaderboard [page]` - Display interactive server leaderboard
- `/mystats` - View your personal statistics and rank
- `/addpoints user points` - Add points to a user (Admin)
- `/setpoints user points` - Set user's points to specific value (Admin)

### 👨‍🏫 Mentor Commands
- `/give_quest student title description [options]` - Create quest for student (Mentors)
- `/submit_starter quest_id proof [image]` - Submit mentor quest (Students)
- `/approve_starter_quest quest_id student approved [notes]` - Review submission (Mentors)
- `/choose_mentor action` - Select or leave mentor
- `/mentor_stats` - View mentor statistics (Admin)

### 🎖️ Rank & Role Commands
- `/getrank rank username image` - Request rank promotion
- `/assignrolepoints role points` - Award points to all role members (Admin)
- `/roleinfo role` - Get detailed role information (Admin)

### 📢 Communication Commands
- `/announce type title description` - Send official sect announcements (Admin)
- `/heavenlyorder roles message` - Send DM to all members with specified roles (Admin)

### 🛠️ Utility Commands
- `/synccommands` - Manually sync slash commands (Admin)
- `/testembed` - Display all embed designs used by the bot
- `/test_reward reward_text` - Test point extraction from reward text (Admin)
- `/bulk_import_points file [preview]` - Import points from another bot (Admin)

## 🎮 Game Specializations

The mentor system supports customizable cultivation paths:

- **Murim Cultivation** - Traditional martial arts path
- **Soul Cultivation** - Spiritual advancement focus  
- **Blood Cultivation** - Dark arts specialization
- **Sword Cultivation** - Weapon mastery path
- **Array Cultivation** - Formation and technique focus
- **Solo Path** - Independent cultivation without mentor

Admins can add custom specializations using `/add_game`.

## 🔧 Channel Configuration

The bot requires several channels to be configured via `/setup_channels`:

### Required Channels
- **Quest List Channel** - New quest announcements
- **Quest Accept Channel** - Quest acceptance notifications
- **Quest Submit Channel** - Quest submission area
- **Quest Approval Channel** - Admin quest review
- **Notification Channel** - General bot notifications
- **Rank Request Channel** - Promotion requests
- **Bounty Channel** - Bounty announcements
- **Bounty Approval Channel** - Bounty review area

### Optional Channels
- **Retirement Channel** - Member departure notifications
- **Funeral Channel** - Farewell messages
- **Reincarnation Channel** - Returning member notifications
- **Announcement Channel** - Official sect announcements

## 📊 Database Schema

The bot uses PostgreSQL with the following main tables:

- `quests` - Quest definitions and metadata
- `quest_progress` - Individual quest tracking
- `leaderboard` - Points and rankings
- `user_stats` - Quest completion statistics
- `mentors` - Mentor system data
- `welcome_automation` - New member onboarding
- `mentor_quests` - Mentor-assigned quests
- `team_quests` - Collaborative quest data
- `bounties` - Community bounty system
- `departed_members` - Member departure tracking
- `channel_config` - Guild channel settings

## 🎨 Features Highlights

### Interactive Elements
- **Pagination Controls** - Navigate through long lists
- **Auto-Refresh** - Real-time updates for leaderboards
- **Button Interactions** - Approve/reject with buttons
- **Dynamic Embeds** - Beautiful, themed message formatting

### Advanced Automation
- **Welcome Flow** - Automatic mentor assignment for new members
- **Point Extraction** - Smart parsing of points from quest rewards
- **Rank Promotion** - Automatic role assignment based on points
- **Team Management** - Auto-disbanding completed teams
- **Reminder System** - 48-hour reminder for incomplete welcome quests

### Comprehensive Logging
- **Command Usage** - Track all bot interactions
- **Error Handling** - Graceful failure management
- **Performance Monitoring** - Database query optimization
- **Admin Actions** - Audit trail for administrative commands

## 🔒 Permissions & Security

### Admin-Only Commands
Commands requiring administrator permissions:
- Channel setup and configuration
- Mentor management
- Point manipulation
- Quest approval/rejection
- Announcement systems

### Mentor Permissions
Special permissions for registered mentors:
- Create personalized quests for students
- Approve/reject mentor quest submissions
- Access to mentor-specific channels

### User Permissions
Standard member capabilities:
- Accept and submit quests
- Join teams and claim bounties
- View statistics and leaderboards
- Request rank promotions

## 📈 Analytics & Monitoring

The bot includes comprehensive tracking:

- **Quest Completion Rates** - Track success percentages
- **User Engagement** - Monitor active participation
- **Point Distribution** - Analyze economy balance
- **Mentor Effectiveness** - Student progress metrics
- **Server Growth** - Member retention statistics

## 🚀 Production Deployment

For Replit deployment:

1. **Environment Variables**: Set `DISCORD_TOKEN` and `DATABASE_URL` in Replit Secrets
2. **Health Check**: Built-in HTTP server on port 5000 for monitoring
3. **Persistent Storage**: PostgreSQL database for all data
4. **Auto-Scaling**: Handles multiple Discord guilds simultaneously
5. **Error Recovery**: Graceful handling of Discord API limitations

## 🆘 Support & Troubleshooting

### Common Issues
- **Commands not appearing**: Use `/synccommands` to refresh
- **Database errors**: Check `DATABASE_URL` configuration
- **Permission errors**: Verify bot has required Discord permissions
- **Channel issues**: Reconfigure channels with `/setup_channels`

### Log Files
- **bot.log** - Comprehensive application logs
- **Console output** - Real-time operation status
- **Error tracking** - Detailed error reporting with stack traces

## 📝 Contributing

The bot is designed with modular architecture:

- **Commands** - Located in `bot/commands.py`
- **Database** - PostgreSQL interface in `bot/sql_database.py`
- **Utilities** - Helper functions in `bot/utils.py`
- **Managers** - Feature-specific managers for quests, leaderboards, etc.

## 📄 License

This project is licensed under the MIT License - see the LICENSE file for details.

---

**Heavenly Demon Sect Discord Bot** - Elevating server engagement through cultivation-themed gamification and community building.
