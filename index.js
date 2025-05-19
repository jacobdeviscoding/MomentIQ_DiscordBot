const { 
  Client, 
  GatewayIntentBits, 
  EmbedBuilder, 
  ActionRowBuilder, 
  ButtonBuilder, 
  ButtonStyle, 
  Events,
  ModalBuilder,
  TextInputBuilder,
  TextInputStyle
} = require('discord.js');
require('dotenv').config();
const express = require('express');
const cors = require('cors');
const axios = require('axios');

// Get environment variables
const clientId = process.env.CLIENT_ID;
const clientSecret = process.env.CLIENT_SECRET;
const port = process.env.PORT || 53134;
const BACKEND_API_URL = process.env.BACKEND_API_URL || 'http://localhost:8000';

// Create Discord client with necessary intents
const client = new Client({ 
  intents: [
    GatewayIntentBits.Guilds, 
    GatewayIntentBits.GuildMessages
  ] 
});

// Add button interaction handler
client.on(Events.InteractionCreate, async interaction => {
  // Handle button interactions
  if (interaction.isButton()) {
    try {
      console.log(`Button clicked: ${interaction.customId} by ${interaction.user.tag}`);
      // Skip handling confirmation buttons here (they're handled separately)
      if (interaction.customId.startsWith('yes_') || interaction.customId.startsWith('no_')) {
        try {
          // Extract the original customId and URL
          const isYes = interaction.customId.startsWith('yes_');
          const remainingPart = interaction.customId.substring(isYes ? 4 : 3); // Remove 'yes_' or 'no_'
          
          let url = null;
          let baseCustomId = remainingPart;
          if (remainingPart.includes('|url:')) {
            const parts = remainingPart.split('|url:');
            baseCustomId = parts[0];
            url = parts[1];
          }
          
          if (!isYes) {
            // User clicked "No" - just close the interaction
            await interaction.update({
              content: 'Action cancelled.',
              components: []
            });
            return;
          }
          
          // User clicked "Yes" - proceed with the action
          
          // Acknowledge the interaction immediately to prevent timeout
          await interaction.update({
            content: 'Processing your request...',
            components: []
          });
          
          // Track the button click by sending to your backend
          try {
            const trackingData = {
              userId: interaction.user.id,
              buttonId: baseCustomId,  // This is the original button's ID
              username: interaction.user.username,
              timestamp: new Date().toISOString(),
              guildId: interaction.guild?.id,
              channelId: interaction.channel?.id,
              messageId: interaction.message?.id
            };
            
            console.log('Sending tracking data to backend:', trackingData);
            
            // Send tracking data to your backend with a timeout
            const response = await axios.post(
              `${BACKEND_API_URL}/api/track-button-click`, 
              trackingData,
              { timeout: 2000 } // 2 second timeout to ensure we can still reply
            );
            
            console.log('Backend tracking response:', response.data);
          } catch (trackingError) {
            // Don't fail the interaction if tracking fails
            console.error('Error tracking button click:', trackingError);
          }
          
          // Reply to the user with the final message
          if (url) {
            // If there's a URL, send it to the user
            await interaction.editReply({ 
              content: `Here's your link: ${url}`,
              components: []
            });
          } else {
            // No URL, just acknowledge the interaction
            await interaction.editReply({ 
              content: `Thanks for confirming!`,
              components: []
            });
          }
        } catch (error) {
          console.error('Error handling confirmation button:', error);
          
          // Try to respond to the user if possible
          if (!interaction.replied && !interaction.deferred) {
            await interaction.reply({ 
              content: 'There was an error processing your request.', 
              ephemeral: true 
            });
          } else {
            await interaction.editReply({
              content: 'There was an error processing your request.',
              components: []
            });
          }
        }
      }
      // Extract URL and base customId
      let url = null;
      let baseCustomId = interaction.customId;
      
      if (interaction.customId.includes('|url:')) {
        const parts = interaction.customId.split('|url:');
        baseCustomId = parts[0];
        url = parts[1];
      }
      
      // Log the interaction
      console.log(`User ${interaction.user.id} clicked button ${baseCustomId}`);
      
      // Create the confirmation message
      const confirmRow = new ActionRowBuilder().addComponents(
        new ButtonBuilder()
          .setCustomId(`yes_${baseCustomId}${url ? `|url:${url}` : ''}`)
          .setLabel('Yes')
          .setStyle(ButtonStyle.Success),
        new ButtonBuilder()
          .setCustomId(`no_${baseCustomId}`)
          .setLabel('No')
          .setStyle(ButtonStyle.Danger)
      );
      
      // Show the confirmation message
      await interaction.reply({
        content: url 
          ? `Are you sure you want to add to your showcase and request sample?` 
          : `Are you sure you want to proceed with ${baseCustomId}?`,
        components: [confirmRow],
        ephemeral: true
      });
    } catch (error) {
      console.error('Error handling button interaction:', error);
      
      // Try to respond to the user if possible
      if (!interaction.replied && !interaction.deferred) {
        await interaction.reply({ 
          content: 'There was an error processing your request.', 
          ephemeral: true 
        });
      }
    }
  }
  
  // Handle confirmation button interactions
  if (interaction.isButton() && (interaction.customId.startsWith('yes_') || interaction.customId.startsWith('no_'))) {
    try {
      console.log('url:', baseCustomId);

      // Extract the original customId and URL
      const isYes = interaction.customId.startsWith('yes_');
      const remainingPart = interaction.customId.substring(isYes ? 4 : 3); // Remove 'yes_' or 'no_'
      
      let url = null;
      let baseCustomId = remainingPart;
      if (remainingPart.includes('|url:')) {
        const parts = remainingPart.split('|url:');
        baseCustomId = parts[0];
        url = parts[1];
      }
      
      if (!isYes) {
        // User clicked "No" - just close the interaction
        await interaction.update({
          content: 'Action cancelled.',
          components: []
        });
        return;
      }
      
      // User clicked "Yes" - proceed with the action
      
      // Acknowledge the interaction immediately to prevent timeout
      await interaction.update({
        content: 'Processing your request...',
        components: []
      });
      
      // Track the button click by sending to your backend
      try {
        const trackingData = {
          userId: interaction.user.id,
          buttonId: baseCustomId,  // This is the original button's ID
          username: interaction.user.username,
          timestamp: new Date().toISOString(),
          guildId: interaction.guild?.id,
          channelId: interaction.channel?.id,
          messageId: interaction.message?.id
        };
        
        console.log('Sending tracking data to backend:', trackingData);
        
        // Send tracking data to your backend with a timeout
        const response = await axios.post(
          `${BACKEND_API_URL}/api/track-button-click`, 
          trackingData,
          { timeout: 2000 } // 2 second timeout to ensure we can still reply
        );
        
        console.log('Backend tracking response:', response.data);
      } catch (trackingError) {
        // Don't fail the interaction if tracking fails
        console.error('Error tracking button click:', trackingError);
      }
      
      // Reply to the user with the final message
      if (url) {
        // If there's a URL, send it to the user
        await interaction.editReply({ 
          content: `Here's your link: ${url}`,
          components: []
        });
      } else {
        // No URL, just acknowledge the interaction
        await interaction.editReply({ 
          content: `Thanks for confirming!`,
          components: []
        });
      }
    } catch (error) {
      console.error('Error handling confirmation button:', error);
      
      // Try to respond to the user if possible
      if (!interaction.replied && !interaction.deferred) {
        await interaction.reply({ 
          content: 'There was an error processing your request.', 
          ephemeral: true 
        });
      } else {
        await interaction.editReply({
          content: 'There was an error processing your request.',
          components: []
        });
      }
    }
  }
});

// Initialize Discord client if not in serverless environment
if (process.env.NODE_ENV !== 'production') {
  // Discord bot login for local development
  client.once('ready', () => {
    console.log(`Bot logged in as ${client.user.tag}`);
  });
  
  client.login(process.env.DISCORD_TOKEN);
}

// Setup Express server for admin website API
const app = express();
app.use(express.json());
app.use(cors()); // Enable CORS for your Vercel frontend

// Function to ensure Discord client is logged in
async function ensureClientLoggedIn() {
  if (!client.isReady()) {
    // Only attempt login if not already logged in
    await client.login(process.env.DISCORD_TOKEN);
    console.log(`Bot logged in as ${client.user.tag}`);
  }
  return client;
}

// API endpoint for admin to create embeds
app.post('/api/create-embed', async (req, res) => {
  try {
    const { 
      channelId, 
      title, 
      description, 
      imageUrl, 
      thumbnailUrl,
      color,
      fields,
      buttons
    } = req.body;
    
    // Log the request for debugging
    console.log('Received create-embed request with buttons:', buttons);
    
    // Validate required fields
    if (!channelId) {
      return res.status(400).json({ error: 'Channel ID is required' });
    }
    if (!title) {
      return res.status(400).json({ error: 'Title is required' });
    }
    if (!description) {
      return res.status(400).json({ error: 'Description is required' });
    }
    
    // Validate admin authentication (implement proper auth)
    // This is a placeholder - implement actual auth
    if (!req.headers.authorization) {
      return res.status(401).json({ error: 'Unauthorized' });
    }
    
    // Ensure client is logged in (important for serverless)
    await ensureClientLoggedIn();
    
    // Create and send embed to Discord
    const embed = await createAndSendEmbed(
      channelId, 
      title, 
      description, 
      imageUrl,
      thumbnailUrl,
      color,
      fields,
      buttons
    );
    
    res.status(200).json({ success: true, embedId: embed.id });
  } catch (error) {
    console.error('Error creating embed:', error);
    res.status(500).json({ error: 'Failed to create embed: ' + error.message });
  }
});

// Function to create and send embed to Discord
async function createAndSendEmbed(
  channelId, 
  title, 
  description, 
  imageUrl,
  thumbnailUrl,
  color = 0x00b4db,
  fields = [],
  buttons = []
) {
  try {
    // Log the channel ID for debugging
    console.log(`Attempting to fetch channel with ID: ${channelId}`);
    
    // Check if the channel ID is valid
    if (!channelId || typeof channelId !== 'string' && typeof channelId !== 'number') {
      throw new Error(`Invalid channel ID format: ${channelId}`);
    }
    
    const channel = await client.channels.fetch(channelId);
    
    if (!channel) {
      throw new Error(`Channel not found with ID: ${channelId}`);
    }
    
    console.log(`Successfully fetched channel: ${channel.name} (${channel.id}), type: ${channel.type}`);
    
    // Create the embed
    const embed = new EmbedBuilder()
      .setTitle(title)
      .setDescription(description)
      .setColor(color || 0x00b4db);
      
    if (imageUrl) embed.setImage(imageUrl);
    if (thumbnailUrl) embed.setThumbnail(thumbnailUrl);
    
    // Add fields if provided
    if (fields && fields.length > 0) {
      fields.forEach(field => {
        if (field.name && field.value) {
          embed.addFields({ 
            name: field.name, 
            value: field.value, 
            inline: field.inline || false 
          });
        }
      });
    }
    
    // Create buttons if provided
    const actionRow = new ActionRowBuilder();
    if (buttons && buttons.length > 0) {
      buttons.forEach(button => {
        if (!button.label) {
          console.warn('Button missing label, skipping');
          return;
        }
        
        // Get the buttonId
        let customId = button.buttonId || button.customId;
        if (!customId) {
          console.warn('Button missing customId/buttonId, generating random ID');
          customId = `btn_${Math.random().toString(36).substring(2, 10)}`;
        }
        
        // Store URL in the customId if it exists
        if (button.url) {
          customId = `${customId}|url:${button.url}`;
        }
        
        // Map string style names to ButtonStyle enum
        let buttonStyle = ButtonStyle.Primary; // Default to Primary
        if (button.style) {
          if (typeof button.style === 'string') {
            switch (button.style.toUpperCase()) {
              case 'SECONDARY': buttonStyle = ButtonStyle.Secondary; break;
              case 'SUCCESS': buttonStyle = ButtonStyle.Success; break;
              case 'DANGER': buttonStyle = ButtonStyle.Danger; break;
              default: buttonStyle = ButtonStyle.Primary;
            }
          } else if (typeof button.style === 'number') {
            buttonStyle = button.style;
          }
        }
        
        // Create the button - always use Primary/Secondary/etc, never Link
        const discordButton = new ButtonBuilder()
          .setLabel(button.label)
          .setStyle(buttonStyle)
          .setCustomId(customId);
        
        // Add emoji if provided
        if (button.emoji) {
          discordButton.setEmoji(button.emoji);
        }
        
        actionRow.addComponents(discordButton);
      });
    }
    
    let message;
    
    // Check if it's a forum channel
    if (channel.type === 15) { // 15 is the channel type for forum channels
      // For forum channels, create a thread
      const thread = await channel.threads.create({
        name: title, // Use the embed title as the thread name
        message: {
          content: description.substring(0, 100) + "...", // Short preview of description
          embeds: [embed],
          components: actionRow.components.length > 0 ? [actionRow] : []
        },
        reason: "Created via admin API"
      });
      
      console.log(`Created forum thread: ${thread.name} (${thread.id})`);
      message = await thread.fetchStarterMessage();
    } else if (channel.isTextBased()) {
      // For regular text channels
      const messageOptions = {
        embeds: [embed]
      };
      
      // Only add components if we have any
      if (actionRow.components.length > 0) {
        messageOptions.components = [actionRow];
      }
      
      message = await channel.send(messageOptions);
    } else {
      throw new Error(`Channel with ID ${channelId} cannot receive messages (not a text channel or forum)`);
    }
    
    return message;
  } catch (error) {
    console.error('Error sending embed:', error);
    throw error;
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
