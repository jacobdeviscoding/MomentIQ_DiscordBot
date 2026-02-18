
const {
  Client,
  GatewayIntentBits,
  ActionRowBuilder,
  ButtonBuilder,
  ButtonStyle,
  Events,
  EmbedBuilder
} = require('discord.js');
require('dotenv').config();
const express = require('express');
const cors = require('cors');
const axios = require('axios');
const https = require('https');
const app = express();

// Create HTTPS agent that ignores SSL certificate errors (for development/testing)
const httpsAgent = new https.Agent({
  rejectUnauthorized: false
});

// Configure axios defaults to handle SSL certificate issues
axios.defaults.httpsAgent = httpsAgent;

// Get environment variables
const port = process.env.PORT || 53134;
const FORUM_CHANNEL_ID = process.env.FORUM_CHANNEL_ID;
const Notification_Channel_ID = '1430793289535066152';

// Discord server and channel IDs
const DISCORD_SERVER_ID = '1262549495535632425';
const START_HERE_CHANNEL_ID = '1332035710475173959';

// Store for tracking invites: { invite_code: auth_session_code }
const inviteToAuthCode = new Map();
// Store for tracking invite uses before a member joins
let cachedInvites = new Map();

// Create Discord client with necessary intents
const client = new Client({
  intents: [
    GatewayIntentBits.Guilds,
    GatewayIntentBits.GuildMessages,
    GatewayIntentBits.GuildMembers,  // Required for tracking member joins
    GatewayIntentBits.MessageContent  // Required for reading message content
  ]
});
app.use(cors({
  origin: ['https://momentiq-admin.vercel.app', 'http://localhost:5173'],
  credentials: true,
  methods: ['GET', 'POST', 'PUT', 'DELETE', 'OPTIONS'],
  allowedHeaders: ['Content-Type', 'Authorization'],
}));
// Add button interaction handler - only for auth button
client.on(Events.InteractionCreate, async interaction => {
  // Handle button interactions
  if (interaction.isButton()) {
    try {
      console.log(`Button clicked: ${interaction.customId} by ${interaction.user.tag}`);

      // Handle auth button from auth embed
      if (interaction.customId === 'auth_button') {
        try {
          console.log(`Auth button clicked by user: ${interaction.user.id} (${interaction.user.tag})`);

          // Defer the reply to prevent timeout
          await interaction.deferReply({ ephemeral: true });

          // Get the auth URL from the API
          const authUrl = `https://api.bemomentiq.com/v1/tiktok/auth/discord-user-auth-verification/?discord_id=${interaction.user.id}`;
          console.log(`Calling auth API: ${authUrl}`);

          const tikTokAuthResponse = await axios.get(authUrl, { timeout: 10000 });

          console.log('TikTok auth verification response:', JSON.stringify(tikTokAuthResponse.data, null, 2));

          const responseData = tikTokAuthResponse.data.data;
          console.log('Response data type:', typeof responseData);
          console.log('Response data value:', responseData);

          // Check if the API returns a URL string (user needs to authenticate)
          if (tikTokAuthResponse.data.success && typeof responseData === 'string' && responseData.startsWith('https://')) {
            // Send the auth URL to the user
            const tiktokAuthUrl = responseData;

            // Create button for TikTok auth
            const authRow = new ActionRowBuilder().addComponents(
              new ButtonBuilder()
                .setLabel("🔐 Authenticate with TikTok")
                .setStyle(ButtonStyle.Link)
                .setURL(tiktokAuthUrl)
            );

            await interaction.editReply({
              content: "Click the button below to authenticate with TikTok:",
              components: [authRow]
            });
            return;
          } else if (tikTokAuthResponse.data.success && responseData?.authenticated) {
            // User is already authenticated - show their info
            const username = responseData.tiktok_username || 'Unknown';
            await interaction.editReply({
              content: `✅ You're already authenticated with TikTok!\n\n**Connected account:** ${username}\n\nYou can now use all features.`
            });
            return;
          } else {
            // Fallback - User is already authenticated
            await interaction.editReply({
              content: "✅ You're already authenticated with TikTok! You can now use all features."
            });
            return;
          }
        } catch (error) {
          console.error('Error handling auth button:', error);
          console.error('Error code:', error.code);
          console.error('Error message:', error.message);
          if (error.response) {
            console.error('Response status:', error.response.status);
            console.error('Response data:', error.response.data);
          }

          // Build appropriate error message
          let errorMessage = 'There was an error processing your request.';

          if (error.code === 'ECONNREFUSED') {
            errorMessage = '❌ Cannot connect to authentication server. The server may be down or unreachable. Please try again later.';
          } else if (error.message?.includes('certificate has expired') || error.code === 'CERT_HAS_EXPIRED') {
            errorMessage = '🔒 SSL certificate error occurred. Please contact support if this issue persists.';
          } else if (error.code === 'ECONNABORTED' || error.message?.includes('timeout')) {
            errorMessage = '⏱️ Request timed out. Please try again in a moment.';
          } else if (error.code === 'ENOTFOUND') {
            errorMessage = '❌ Cannot resolve authentication server address. Please check your internet connection.';
          }

          try {
            if (!interaction.replied && !interaction.deferred) {
              await interaction.reply({
                content: errorMessage,
                ephemeral: true
              });
            } else if (interaction.deferred) {
              await interaction.editReply({
                content: errorMessage
              });
            }
          } catch (replyError) {
            console.error('Error sending error reply:', replyError);
          }
        }
        return;
      }

      // Handle TikTok Unauthorize button
      if (interaction.customId === 'tiktok_unauthorize') {
        try {
          await interaction.deferReply({ ephemeral: true });

          const discordId = interaction.user.id;
          console.log(`🔓 Unauthorize button clicked by user ${interaction.user.tag} (${discordId})`);

          // Call the unauthorize API
          const unauthorizeResponse = await axios.delete(
            `https://api.bemomentiq.com/v1/tiktok/auth/unauthorize/?discord_id=${discordId}`,
            { timeout: 10000 }
          );

          console.log('Unauthorize response:', unauthorizeResponse.data);

          if (unauthorizeResponse.data.success) {
            const authLink = unauthorizeResponse.data.data;
            const message = unauthorizeResponse.data.message;

            // Create button for re-authorization
            const authRow = new ActionRowBuilder().addComponents(
              new ButtonBuilder()
                .setLabel("🔗 Un-authorize with TikTok")
                .setStyle(ButtonStyle.Link)
                .setURL(authLink)
            );

            await interaction.editReply({
              content: `✅ ${message}\n\nClick the button below to unauthorize:`,
              components: [authRow]
            });
          } else {
            await interaction.editReply({
              content: `❌ Failed to unauthorize: ${unauthorizeResponse.data.message || 'Unknown error'}`,
              components: []
            });
          }
        } catch (error) {
          console.error('Error handling unauthorize button:', error);

          let errorMessage = '❌ Failed to process unauthorize request.';
          if (error.response) {
            errorMessage += `\nError: ${error.response.data?.message || error.response.statusText}`;
          } else if (error.message) {
            errorMessage += `\nError: ${error.message}`;
          }

          if (!interaction.replied && !interaction.deferred) {
            await interaction.reply({ content: errorMessage, ephemeral: true });
          } else {
            await interaction.editReply({ content: errorMessage, components: [] });
          }
        }
        return;
      }
    } catch (error) {
      console.error('Error handling button interaction:', error);

      // Build appropriate error message
      let errorMessage = 'There was an error processing your request.';
      if (error.message?.includes('certificate has expired') || error.code === 'CERT_HAS_EXPIRED') {
        errorMessage = '🔒 SSL certificate error occurred. Please contact support if this issue persists.';
      } else if (error.code === 'ECONNABORTED' || error.message?.includes('timeout')) {
        errorMessage = '⏱️ Request timed out. Please try again in a moment.';
      }

      // Try to respond to the user if possible
      if (!interaction.replied && !interaction.deferred) {
        await interaction.reply({
          content: errorMessage,
          ephemeral: true
        });
      }
    }
  }
});

// Initialize Discord client if not in serverless environment
if (process.env.NODE_ENV !== 'production') {
  // Discord bot login for local development
  client.once('ready', async () => {
    console.log(`Bot logged in as ${client.user.tag}`);

    // Cache invites for invite tracking
    const guild = client.guilds.cache.get(DISCORD_SERVER_ID);
    if (guild) {
      await cacheInvites(guild);
    }

    // Post auth embed to forum channel on startup
    if (FORUM_CHANNEL_ID) {
      try {
        console.log(`Posting auth embed to forum channel: ${FORUM_CHANNEL_ID}`);
        const defaultDescription = `🎯 Boost Your Commissions Automatically with Our Smart Workflow!

Hey creators! 👋
**HUGE NEWS - Affiliate Commission Max is LIVE!** 
Maximize your commission rates for over 100,000 products automatically with 2 clicks. For free.

💸 The Most Powerful Affiliate Tool in the US Ecosystem (FREE)
• We built tech that automatically gives you the highest rate available on all of the 100,000+ top-selling products we have exclusive bonus commissions for
• It checks your showcase daily, and automatically updates product links with highest commission rate available
• This means NO MORE TAP links, simply request samples from sellers and we take care of the rest:

✨ Daily Sync: We track all your sample applications automatically.
🔍 Smart Matching: Finds products from ongoing campaigns that match your samples.
💰 Higher Commissions: Detects better commission offers and updates your showcase.
⚡ Instant Updates: Get notified in the channel whenever a product is replaced with a higher-earning one. You can check the update in <#${Notification_Channel_ID}> every day!
📈 More Revenue, Less Effort: You focus on creating, we handle the optimization.

It’s literally free money once you turned on.
And it's free.
💰 Boost Take-home Earnings by 10%-23%
During testing phases, we've seen creators boost their earnings by 10%-23% with this
📈 Why? We Have Too Many Bonus Commissions to Give You
We represent 41,000+ products that we have bonus commissions for. That's way too many to get you all unique links for.
🪄 Automated Affiliate Commission Max
This automates rewarding you for promoting any of our 41,000 products.

Click below to get started 👇`;

        // await createAndSendAuthEmbed(FORUM_CHANNEL_ID, defaultDescription);
        // await testUpdateMessage();
      } catch (error) {
        console.error('❌ Error posting auth embed to forum channel:', error);
      }
    }
  });

  client.login(process.env.DISCORD_TOKEN);
}

// Cache invites when bot starts and when invites change
async function cacheInvites(guild) {
  try {
    const invites = await guild.invites.fetch();
    cachedInvites = new Map(invites.map(inv => [inv.code, inv.uses]));
    console.log(`📋 Cached ${cachedInvites.size} invites for guild ${guild.name}`);
  } catch (error) {
    console.error('Error caching invites:', error);
  }
}

// Listen for new members joining
client.on(Events.GuildMemberAdd, async member => {
  try {
    console.log(`👋 New member joined: ${member.user.tag} (${member.id})`);

    // Fetch current invites
    const newInvites = await member.guild.invites.fetch();

    // Find which invite was used (the one with increased uses)
    let usedInvite = null;
    for (const [code, invite] of newInvites) {
      const oldUses = cachedInvites.get(code) || 0;
      if (invite.uses > oldUses) {
        usedInvite = invite;
        break;
      }
    }

    // Update cache
    cachedInvites = new Map(newInvites.map(inv => [inv.code, inv.uses]));

    if (!usedInvite) {
      console.log('⚠️ Could not determine which invite was used');
      return;
    }

    console.log(`🔗 Invite used: ${usedInvite.code}`);

    // Check if this invite is tracked for auto-linking
    const authCode = inviteToAuthCode.get(usedInvite.code);
    if (!authCode) {
      console.log(`ℹ️ Invite ${usedInvite.code} is not tracked for auto-linking`);
      return;
    }

    console.log(`🎯 Auto-linking: invite=${usedInvite.code}, authCode=${authCode}, discordId=${member.id}`);

    // Call the link API to connect Discord to TikTok
    try {
      const linkResponse = await axios.post(
        `https://api.bemomentiq.com/v1/tiktok/auth/link/`,
        null,
        {
          params: {
            code: authCode,
            discord_id: member.id
          },
          timeout: 10000
        }
      );

      if (linkResponse.data.success) {
        console.log(`✅ Auto-linked successfully: ${member.user.tag} -> ${linkResponse.data.data?.tiktok_username || 'TikTok account'}`);

        // Send welcome DM to the user
        try {
          await member.send({
            embeds: [
              new EmbedBuilder()
                .setTitle('✅ TikTok Account Connected!')
                .setDescription(`Your TikTok account has been automatically linked to your Discord.\n\n**Welcome to the server!** You can now use all features.`)
                .setColor(0x10b981)
            ]
          });
        } catch (dmError) {
          console.log('Could not send DM to user (DMs might be disabled)');
        }

        // Clean up the tracking
        inviteToAuthCode.delete(usedInvite.code);
      } else {
        console.error(`❌ Auto-link failed: ${linkResponse.data.message}`);
      }
    } catch (linkError) {
      console.error('Error calling link API:', linkError.message);
    }

  } catch (error) {
    console.error('Error handling new member:', error);
  }
});

// Setup Express server for admin website API
app.use(express.json());

// Function to ensure Discord client is logged in
async function ensureClientLoggedIn() {
  if (!client.isReady()) {
    // Only attempt login if not already logged in
    await client.login(process.env.DISCORD_TOKEN);
    console.log(`Bot logged in as ${client.user.tag}`);
  }
  return client;
}



// API endpoint to post authorization embed to a channel
app.post('/api/post-auth-embed', async (req, res) => {
  try {
    const {
      channelId,
      description
    } = req.body;

    // Validate required fields
    if (!channelId) {
      return res.status(400).json({ error: 'Channel ID is required' });
    }

    // Use default description if not provided
    const embedDescription = description || `🎯 Boost Your Commissions Automatically with Our Smart Workflow!

Hey creators! 👋
We've built a system that helps you maximize your TikTok Shop earnings effortlessly.
Once you authorize, our automation handles everything for you:

✨ Daily Sync: We track all your sample applications automatically.
🔍 Smart Matching: Finds products from ongoing campaigns that match your samples.
💰 Higher Commissions: Detects better commission offers and updates your showcase.
⚡ Instant Updates: Get notified in the channel whenever a product is replaced with a higher-earning one. You can check the update in <#${channelId}> every day!
📈 More Revenue, Less Effort: You focus on creating, we handle the optimization.

Click below to get started 👇`;

    // Validate admin authentication (implement proper auth)
    if (!req.headers.authorization) {
      return res.status(401).json({ error: 'Unauthorized' });
    }

    // Ensure client is logged in (important for serverless)
    await ensureClientLoggedIn();

    // Create and send auth embed to Discord
    const message = await createAndSendAuthEmbed(channelId, embedDescription);

    res.status(200).json({ success: true, messageId: message.id });
  } catch (error) {
    console.error('Error posting auth embed:', error);
    res.status(500).json({ error: 'Failed to post auth embed: ' + error.message });
  }
});

// API endpoint to edit an existing authorization embed message
app.put('/api/edit-auth-embed', async (req, res) => {
  try {
    const {
      channelId,
      messageId,
      description
    } = req.body;

    // Validate required fields
    if (!channelId) {
      return res.status(400).json({ error: 'Channel ID is required' });
    }
    if (!messageId) {
      return res.status(400).json({ error: 'Message ID is required' });
    }

    // Use default description if not provided
    const embedDescription = description || `🎯 Boost Your Commissions Automatically with Our Smart Workflow!

Hey creators! 👋
**HUGE NEWS - Affiliate Commission Max is LIVE!** 
Maximize your commission rates for over 100,000 products automatically with 2 clicks. For free.

💸 The Most Powerful Affiliate Tool in the US Ecosystem (FREE)
• We built tech that automatically gives you the highest rate available on all of the 100,000+ top-selling products we have exclusive bonus commissions for
• It checks your showcase daily, and automatically updates product links with highest commission rate available
• This means NO MORE TAP links, simply request samples from sellers and we take care of the rest:

✨ Daily Sync: We track all your sample applications automatically.
🔍 Smart Matching: Finds products from ongoing campaigns that match your samples.
💰 Higher Commissions: Detects better commission offers and updates your showcase.
⚡ Instant Updates: Get notified in the channel whenever a product is replaced with a higher-earning one. You can check the update in <#${Notification_Channel_ID}> every day!
📈 More Revenue, Less Effort: You focus on creating, we handle the optimization.

It’s literally free money once you turned on.
And it's free.
💰 Boost Take-home Earnings by 10%-23%
During testing phases, we've seen creators boost their earnings by 10%-23% with this
📈 Why? We Have Too Many Bonus Commissions to Give You
We represent 100,000+ products that we have bonus commissions for. That's way too many to get you all unique links for.
🪄 Automated Affiliate Commission Max
This automates rewarding you for promoting any of our 100,000 products.

Click below to get started 👇`;

    // Validate admin authentication (implement proper auth)
    if (!req.headers.authorization) {
      return res.status(401).json({ error: 'Unauthorized' });
    }

    // Ensure client is logged in (important for serverless)
    await ensureClientLoggedIn();

    // Edit the existing auth embed message
    const editedMessage = await editAuthEmbed(channelId, messageId, embedDescription);

    res.status(200).json({
      success: true,
      messageId: editedMessage.id,
      channelId: editedMessage.channelId,
      edited: true
    });
  } catch (error) {
    console.error('Error editing auth embed:', error);
    res.status(500).json({ error: 'Failed to edit auth embed: ' + error.message });
  }
});

// Endpoint to send TikTok Unauthorize message to a channel
app.post('/api/send-unauthorize-message', async (req, res) => {
  try {
    const { channel_id } = req.body;
    const targetChannelId = channel_id || '1439040643728150699'; // Default channel

    console.log(`📤 Sending unauthorize message to channel ${targetChannelId}`);

    const channel = await client.channels.fetch(targetChannelId);
    if (!channel) {
      return res.status(404).json({ success: false, error: 'Channel not found' });
    }

    // Create the embed
    const embed = new EmbedBuilder()
      .setTitle('🔓 TikTok Account Management')
      .setDescription(
        '**Need to switch TikTok accounts?**\n\n' +
        'Click the button below to unauthorize your current TikTok account. ' +
        'You will receive a new authorization link to connect a different account.'
      )
      .setColor(0xFF6B6B)
      .setFooter({ text: 'This action will disconnect your current TikTok account' });

    // Create the unauthorize button
    const actionRow = new ActionRowBuilder().addComponents(
      new ButtonBuilder()
        .setCustomId('tiktok_unauthorize')
        .setLabel('🔓 Unauthorize TikTok')
        .setStyle(ButtonStyle.Danger)
    );

    const message = await channel.send({
      embeds: [embed],
      components: [actionRow]
    });

    console.log(`✅ Unauthorize message sent to channel ${targetChannelId}, message ID: ${message.id}`);

    res.json({
      success: true,
      message_id: message.id,
      channel_id: targetChannelId
    });
  } catch (error) {
    console.error('Error sending unauthorize message:', error);
    res.status(500).json({ success: false, error: error.message });
  }
});

// Endpoint to create unique Discord invite for auto-linking
app.post('/api/create-discord-invite', async (req, res) => {
  try {
    const { auth_code } = req.body;

    if (!auth_code) {
      return res.status(400).json({ success: false, error: 'auth_code is required' });
    }

    console.log(`🔗 Creating Discord invite for auth code: ${auth_code}`);

    // Ensure client is logged in
    await ensureClientLoggedIn();

    // Fetch the channel
    const channel = await client.channels.fetch(START_HERE_CHANNEL_ID);
    if (!channel) {
      return res.status(404).json({ success: false, error: 'Channel not found' });
    }

    // Create unique invite
    const invite = await channel.createInvite({
      maxAge: 1800,     // 30 minutes
      maxUses: 1,       // Only 1 use
      unique: true,     // Generate unique code
      reason: `TikTok auth code: ${auth_code}`
    });

    console.log(`✅ Created invite: ${invite.code} for auth code: ${auth_code}`);

    // Store mapping for auto-linking
    inviteToAuthCode.set(invite.code, auth_code);

    // Update cached invites
    const guild = client.guilds.cache.get(DISCORD_SERVER_ID);
    if (guild) {
      await cacheInvites(guild);
    }

    res.json({
      success: true,
      invite_code: invite.code,
      invite_url: `https://discord.gg/${invite.code}`,
      expires_at: new Date(Date.now() + 1800000).toISOString() // 30 minutes
    });

  } catch (error) {
    console.error('Error creating Discord invite:', error);
    res.status(500).json({ success: false, error: error.message });
  }
});

async function createAndSendAuthEmbed(channelId, description) {
  try {
    console.log(`Attempting to fetch channel with ID: ${channelId}`);

    // Check if the channel ID is valid
    if (!channelId || (typeof channelId !== 'string' && typeof channelId !== 'number')) {
      throw new Error(`Invalid channel ID format: ${channelId}`);
    }

    const channel = await client.channels.fetch(channelId);

    if (!channel) {
      throw new Error(`Channel not found with ID: ${channelId}`);
    }

    console.log(`Successfully fetched channel: ${channel.name} (${channel.id}), type: ${channel.type}`);

    // Check bot permissions in the channel
    if (channel.isTextBased()) {
      const botMember = await channel.guild.members.fetch(client.user.id);
      const permissions = channel.permissionsFor(botMember);
      console.log('Bot permissions in channel:', {
        sendMessages: permissions.has('SendMessages'),
        embedLinks: permissions.has('EmbedLinks'),
        useExternalEmojis: permissions.has('UseExternalEmojis'),
        createPublicThreads: permissions.has('CreatePublicThreads'),
        createPrivateThreads: permissions.has('CreatePrivateThreads'),
        sendMessagesInThreads: permissions.has('SendMessagesInThreads')
      });
    }

    // Create auth button
    const authButton = new ButtonBuilder()
      .setCustomId('auth_button')
      .setLabel('🔐 Authorize with TikTok')
      .setStyle(ButtonStyle.Primary);

    const authRow = new ActionRowBuilder().addComponents(authButton);

    let message;

    // Check if it's a forum channel
    if (channel.type === 15) { // 15 is the channel type for forum channels
      // For forum channels, create a thread
      const thread = await channel.threads.create({
        name: 'TikTok Authorization',
        message: {
          content: description,
          components: [authRow]
        },
        reason: "Created via admin API"
      });

      console.log(`Created forum thread: ${thread.name} (${thread.id})`);
      message = await thread.fetchStarterMessage();
    } else if (channel.isTextBased()) {
      // For regular text channels
      message = await channel.send({
        content: description,
        components: [authRow]
      });
      console.log('Auth message sent successfully with ID:', message.id);
    } else {
      throw new Error(`Channel with ID ${channelId} cannot receive messages`);
    }

    return message;
  } catch (error) {
    console.error('Error sending auth message:', error);
    throw error;
  }
}

async function editAuthEmbed(channelId, messageId, description) {
  try {
    console.log(`Attempting to edit message ${messageId} in channel ${channelId}`);

    // Validate input parameters
    if (!channelId || (typeof channelId !== 'string' && typeof channelId !== 'number')) {
      throw new Error(`Invalid channel ID format: ${channelId}`);
    }
    if (!messageId || (typeof messageId !== 'string' && typeof messageId !== 'number')) {
      throw new Error(`Invalid message ID format: ${messageId}`);
    }

    // Fetch the channel
    const channel = await client.channels.fetch(channelId);
    if (!channel) {
      throw new Error(`Channel not found with ID: ${channelId}`);
    }

    console.log(`Successfully fetched channel: ${channel.name} (${channel.id}), type: ${channel.type}`);

    // Check bot permissions for editing messages
    if (channel.isTextBased()) {
      const botMember = await channel.guild.members.fetch(client.user.id);
      const permissions = channel.permissionsFor(botMember);

      if (!permissions.has('SendMessages')) {
        throw new Error('Bot lacks permission to send messages in this channel');
      }

      console.log('Bot permissions in channel:', {
        sendMessages: permissions.has('SendMessages'),
        embedLinks: permissions.has('EmbedLinks'),
        useExternalEmojis: permissions.has('UseExternalEmojis'),
        manageMessages: permissions.has('ManageMessages')
      });
    }

    // Create auth button (same as in createAndSendAuthEmbed)
    const authButton = new ButtonBuilder()
      .setCustomId('auth_button')
      .setLabel('🔐 Authorize with TikTok')
      .setStyle(ButtonStyle.Primary);

    const authRow = new ActionRowBuilder().addComponents(authButton);

    let message;

    // Handle different channel types
    if (channel.type === 15) { // Forum channel
      // For forum channels, we need to fetch the thread first
      const thread = await client.channels.fetch(channelId);
      if (!thread.isThread()) {
        throw new Error(`Channel ${channelId} is not a thread in a forum channel`);
      }

      // Fetch the message from the thread
      message = await thread.messages.fetch(messageId);
      if (!message) {
        throw new Error(`Message not found with ID: ${messageId} in thread ${channelId}`);
      }

      // Check if the bot is the author of the message
      if (message.author.id !== client.user.id) {
        throw new Error('Bot can only edit its own messages');
      }

      // Edit the message
      message = await message.edit({
        content: description,
        components: [authRow]
      });

      console.log(`Successfully edited message ${messageId} in forum thread ${channelId}`);
    } else if (channel.isTextBased()) {
      // For regular text channels
      message = await channel.messages.fetch(messageId);
      if (!message) {
        throw new Error(`Message not found with ID: ${messageId} in channel ${channelId}`);
      }

      // Check if the bot is the author of the message
      if (message.author.id !== client.user.id) {
        throw new Error('Bot can only edit its own messages');
      }

      // Edit the message
      message = await message.edit({
        content: description,
        components: [authRow]
      });

      console.log(`Successfully edited message ${messageId} in channel ${channelId}`);
    } else {
      throw new Error(`Channel with ID ${channelId} does not support message editing`);
    }

    return message;
  } catch (error) {
    console.error('Error editing auth message:', error);

    // Provide more specific error messages
    if (error.code === 10008) {
      throw new Error(`Message not found: The message with ID ${messageId} does not exist or has been deleted`);
    } else if (error.code === 10003) {
      throw new Error(`Channel not found: The channel with ID ${channelId} does not exist or the bot lacks access`);
    } else if (error.code === 50001) {
      throw new Error('Missing access: The bot lacks permission to access this channel or message');
    } else if (error.code === 50013) {
      throw new Error('Missing permissions: The bot lacks permission to edit messages in this channel');
    }

    throw error;
  }
}

async function editAuthEmbedWithEmbed(channelId, messageId, content, embed) {
  try {
    console.log(`Attempting to edit message ${messageId} in channel ${channelId} with embed`);

    // Validate input parameters
    if (!channelId || (typeof channelId !== 'string' && typeof channelId !== 'number')) {
      throw new Error(`Invalid channel ID format: ${channelId}`);
    }
    if (!messageId || (typeof messageId !== 'string' && typeof messageId !== 'number')) {
      throw new Error(`Invalid message ID format: ${messageId}`);
    }

    // Fetch the channel
    const channel = await client.channels.fetch(channelId);
    if (!channel) {
      throw new Error(`Channel not found with ID: ${channelId}`);
    }

    console.log(`Successfully fetched channel: ${channel.name} (${channel.id}), type: ${channel.type}`);

    // Create auth button
    const authButton = new ButtonBuilder()
      .setCustomId('auth_button')
      .setLabel('🔐 Authorize with TikTok')
      .setStyle(ButtonStyle.Primary);

    const authRow = new ActionRowBuilder().addComponents(authButton);

    let message;

    // Handle different channel types
    if (channel.type === 15) { // Forum channel
      const thread = await client.channels.fetch(channelId);
      if (!thread.isThread()) {
        throw new Error(`Channel ${channelId} is not a thread in a forum channel`);
      }

      message = await thread.messages.fetch(messageId);
      if (!message) {
        throw new Error(`Message not found with ID: ${messageId} in thread ${channelId}`);
      }

      if (message.author.id !== client.user.id) {
        throw new Error('Bot can only edit its own messages');
      }

      // Edit the message with content, embed, and button
      message = await message.edit({
        content: content,
        embeds: [embed],
        components: [authRow]
      });

      console.log(`Successfully edited message ${messageId} in forum thread ${channelId} with embed`);
    } else if (channel.isTextBased()) {
      message = await channel.messages.fetch(messageId);
      if (!message) {
        throw new Error(`Message not found with ID: ${messageId} in channel ${channelId}`);
      }

      if (message.author.id !== client.user.id) {
        throw new Error('Bot can only edit its own messages');
      }

      // Edit the message with content, embed, and button
      message = await message.edit({
        content: content,
        embeds: [embed],
        components: [authRow]
      });

      console.log(`Successfully edited message ${messageId} in channel ${channelId} with embed`);
    } else {
      throw new Error(`Channel with ID ${channelId} does not support message editing`);
    }

    return message;
  } catch (error) {
    console.error('Error editing auth message with embed:', error);

    // Provide more specific error messages
    if (error.code === 10008) {
      throw new Error(`Message not found: The message with ID ${messageId} does not exist or has been deleted`);
    } else if (error.code === 10003) {
      throw new Error(`Channel not found: The channel with ID ${channelId} does not exist or the bot lacks access`);
    } else if (error.code === 50001) {
      throw new Error('Missing access: The bot lacks permission to access this channel or message');
    } else if (error.code === 50013) {
      throw new Error('Missing permissions: The bot lacks permission to edit messages in this channel');
    }

    throw error;
  }
}

// Add this function to test the message update with embed
async function testUpdateMessage() {
  try {
    console.log('🔄 Testing message update...');

    const messageId = "1430948048355328076";
    const channelId = FORUM_CHANNEL_ID; // Using your forum channel ID

    // Main message content (outside the embed)
    const mainContent = `Hi Creators! 👋
**HUGE NEWS - Affiliate Commission Max is LIVE!**
Maximize your commission rates for 100,000 products automatically with 2 clicks. For free.
`;

    // Create the embed (the gray box)
    const embed = new EmbedBuilder()
      .setAuthor({
        name: 'Alex - MomentIQ Founder & CEO',
        iconURL: 'https://i.ibb.co/DHbhxv6x/download.jpg'
      })
      .setDescription(`🌱 **The Most Powerful Affiliate Tool in the US Ecosystem (FREE)**

• We built tech that automatically gives you the highest rate available on all of the 100,000+ top-selling products we have exclusive bonus commissions for.
• It checks your showcase every day and automatically updates product links only when a higher commission rate is available. It never replaces a link with one that pays less.
• This means NO MORE TAP links, simply request samples from sellers and we take care of the rest.

It's literally **free money** once you turned on.

💰 **Boost Take-home Earnings by 10%-23%**
During testing phases, we've seen **creators boost their earnings by 10%-23% with this**

📈 **Why? We Have Too Many Bonus Commissions to Give You**
We represent 100,000+ products that we have bonus commissions for. That's way too many to get you all unique links for.

🏆 **Shoutout to Our Community Engineering Team**
It's taken almost a year of development and testing (huge thanks to all of you early beta testers!) to deliver this very special tech, just For You.

**Click below to get started** 👇`)
      .setColor(0x5865F2); // Discord blurple color

    // Ensure client is logged in
    await ensureClientLoggedIn();

    // Update the message with both content and embed
    const result = await editAuthEmbedWithEmbed(channelId, messageId, mainContent, embed);

    console.log('✅ Message updated successfully!');
    console.log(`📍 Message ID: ${result.id}`);
    console.log(`📍 Channel ID: ${result.channelId}`);

  } catch (error) {
    console.error('❌ Error updating message:', error.message);
  }
}

// Health check endpoint
app.get('/api/health', (req, res) => {
  res.status(200).json({ status: 'ok' });
});

// Start Express server if not in serverless environment
if (process.env.NODE_ENV !== 'production') {
  app.listen(port, () => console.log(`Admin API running at http://localhost:${port}`));
}

// Export the Express app for Vercel
module.exports = app;
