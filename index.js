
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
const app = express();

// Get environment variables
const clientId = process.env.CLIENT_ID;
const clientSecret = process.env.CLIENT_SECRET;
const port = process.env.PORT || 53134;
const BACKEND_API_URL = process.env.BACKEND_API_URL;

// Create Discord client with necessary intents
const client = new Client({
  intents: [
    GatewayIntentBits.Guilds,
    GatewayIntentBits.GuildMessages
  ]
});
app.use(cors({
  origin: ['https://momentiq-admin.vercel.app', 'http://localhost:5173'],
  credentials: true,
  methods: ['GET', 'POST', 'PUT', 'DELETE', 'OPTIONS'],
  allowedHeaders: ['Content-Type', 'Authorization'],
}));
// Add button interaction handler
client.on(Events.InteractionCreate, async interaction => {
  // Handle button interactions
  if (interaction.isButton()) {
    try {
      console.log(`Button clicked: ${interaction.customId} by ${interaction.user.tag}`);
      console.log(`Current products data:`, products);
      console.log(`Current product images:`, productImages);
      
      // Get the message that contains the embed to access its stored data
      const message = interaction.message;
      
      // Try to extract product data from the message
      if (message && message.embeds && message.embeds[0]) {
        // Check if we have product data in the footer or somewhere else
        const embed = message.embeds[0];
        
        // If we don't have products data, try to get it from the message
        if (!products || products.length === 0) {
          // Try to extract product data from fields
          const fields = embed.fields || [];
          products = fields.map((field, index) => {
            const name = field.name.replace(/^P\d+:\s*/, '');
            return {
              name: name,
              price: name,
              description: field.value || 'No description available',
              index: index
            };
          });
        }
        
        // If we don't have product images, try to get them
        if (!productImages || productImages.length === 0) {
          // Start with the current image
          productImages = [embed.image ? embed.image.url : null].filter(Boolean);
          
          // If we have a footer with image count, we know there are multiple images
          const footer = embed.footer ? embed.footer.text : '';
          const imageCountMatch = footer.match(/Image\s+(\d+)\/(\d+)/);
          
          if (imageCountMatch && imageCountMatch[2] > 1) {
            // We know there are multiple images, but we only have the current one
            // We'll need to handle this in the navigation logic
            console.log(`Message has multiple images: ${imageCountMatch[2]}`);
          }
        }
      }
      
      // Handle image navigation buttons
      if (interaction.customId.startsWith('prev_image:') || interaction.customId.startsWith('next_image:')) {
        // Navigation button handling
        const currentIndex = parseInt(interaction.customId.split(':')[1]);
        let newIndex = currentIndex;
        
        if (interaction.customId.startsWith('prev_image:')) {
          newIndex = Math.max(0, currentIndex - 1);
        } else {
          newIndex = Math.min(productImages.length - 1, currentIndex + 1);
        }
        
        // Get the message that contains the embed
        const message = interaction.message;
        const embed = EmbedBuilder.from(message.embeds[0]);
        
        // Update the embed with the new image
        if (productImages[newIndex]) {
          embed.setImage(productImages[newIndex]);
        }
        
        embed.setFooter({ 
          text: `${embed.data.title || 'Product'} • Image ${newIndex + 1}/${productImages.length} • Viewed by ${interaction.user.username}` 
        });
        
        // Create updated navigation buttons
        const updatedGalleryButtons = new ActionRowBuilder().addComponents(
          new ButtonBuilder()
            .setLabel("◀️ Previous")
            .setStyle(ButtonStyle.Secondary)
            .setCustomId(`prev_image:${newIndex}`)
            .setDisabled(newIndex === 0),
          new ButtonBuilder()
            .setLabel("Next ▶️")
            .setStyle(ButtonStyle.Secondary)
            .setCustomId(`next_image:${newIndex}`)
            .setDisabled(newIndex === productImages.length - 1)
        );
        
        // Keep other component rows the same
        const updatedComponents = [updatedGalleryButtons];
        for (let i = 1; i < message.components.length; i++) {
          updatedComponents.push(ActionRowBuilder.from(message.components[i]));
        }
        
        // Reply with ephemeral message showing the updated view
        await interaction.reply({
          embeds: [embed],
          components: updatedComponents,
          ephemeral: true
        });
        
        return; // Important: return here to prevent further execution
      }
      
      // Handle product details buttons
      else if (interaction.customId.startsWith('product_details:')) {
        const productIndex = parseInt(interaction.customId.split(':')[1]);
        
        // Make sure we have products data
        if (!products || products.length === 0) {
          console.log('No products data available for modal');
          await interaction.reply({ 
            content: "Product information not available.", 
            ephemeral: true 
          });
          return;
        }
        
        const product = products[productIndex];
        
        if (!product) {
          console.log(`Product at index ${productIndex} not found`);
          await interaction.reply({ 
            content: "Product information not available.", 
            ephemeral: true 
          });
          return;
        }
        
        console.log(`Showing modal for product:`, product);
        
        // Create modal with product details
        const modal = new ModalBuilder()
          .setCustomId(`product_modal:${productIndex}`)
          .setTitle(`${product.name || `Product ${productIndex+1}`} Details`);
        
        // Add product information to modal
        const descriptionInput = new TextInputBuilder()
          .setCustomId('description')
          .setLabel('Product Description')
          .setStyle(TextInputStyle.Paragraph)
          .setValue(product.description || 'No description available')
          .setRequired(false);
        
        // Add price if available
        const priceInput = new TextInputBuilder()
          .setCustomId('price')
          .setLabel('Price & Details')
          .setStyle(TextInputStyle.Short)
          .setValue(product.price || 'N/A')
          .setRequired(false);
        
        // Add inputs to modal
        modal.addComponents(
          new ActionRowBuilder().addComponents(descriptionInput),
          new ActionRowBuilder().addComponents(priceInput)
        );
        
        // Show the modal
        await interaction.showModal(modal);
        return; // Important: return here to prevent further execution
      }
      
      // Handle confirmation buttons (yes/no)
      else if (interaction.customId.startsWith('yes_') || interaction.customId.startsWith('no_')) {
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

          try {
            console.log(`Verifying TikTok authorization for user ${interaction.user.id}`);

            const tikTokAuthResponse = await axios.get(
              `http://api.bemomentiq.com/v1/tiktok/auth/discord-user-auth-verification/?discord_id=${interaction.user.id}`,
              { timeout: 3000 }
            );

            console.log('TikTok auth verification response:', tikTokAuthResponse.data);

            // If the API returns a URL, the user needs to authenticate
            if (tikTokAuthResponse.data.success && tikTokAuthResponse.data.data && tikTokAuthResponse.data.data.startsWith('https://')) {
              // Send the auth URL to the user
              const authUrl = tikTokAuthResponse.data.data;

              // Create button for TikTok auth
              const authRow = new ActionRowBuilder().addComponents(
                new ButtonBuilder()
                  .setLabel("Authenticate with TikTok")
                  .setStyle(ButtonStyle.Link)
                  .setURL(authUrl)
              );

              await interaction.editReply({
                content: "You need to authenticate with TikTok before proceeding:",
                components: [authRow]
              });
              return;
            }

            // User is authenticated with TikTok, proceed with adding to showcase
            if (url) {
              try {
                console.log(`Adding product to showcase for user ${interaction.user.id}, product URL: ${url}`);
                
                // Call the API to add product to showcase
                const showcaseResponse = await axios.post(
                  `http://api.bemomentiq.com/v1/tiktok/creator/add-to-showcase/`,
                  {
                    add_type: "PRODUCT_ID",
                    product_ids: [url],
                    discord_id: interaction.user.id
                  },
                  { 
                    headers: { 'Content-Type': 'application/json' },
                    timeout: 5000 
                  }
                );
                
                console.log('Add to showcase response:', showcaseResponse.data);
                
                // Check if the request was successful
                if (showcaseResponse.data.success) {
                  await interaction.editReply({
                    content: `✅ Product successfully added to your TikTok showcase!`,
                    components: []
                  });
                } else {
                  await interaction.editReply({
                    content: `❌ Failed to add product to showcase: ${showcaseResponse.data.message || 'Unknown error'}`,
                    components: []
                  });
                }
              } catch (showcaseError) {
                console.error('Error adding to showcase:', showcaseError);
                await interaction.editReply({
                  content: `❌ Failed to add product to showcase. Please try again later.`,
                  components: []
                });
              }
            } else {
              // No URL, just acknowledge the interaction
              await interaction.editReply({
                content: `Thanks for confirming!`,
                components: []
              });
            }
          } catch (error) {
            console.error('Error processing confirmation:', error);
            await interaction.editReply({
              content: 'There was an error processing your request.',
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
        return; // Important: return here to prevent the code below from executing
      }

      // Handle regular buttons (not confirmation, navigation, or product details)
      else {
        try {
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
          
          // First, defer the reply to prevent timeout
          await interaction.deferReply({ ephemeral: true });
          
          console.log(`Verifying TikTok authorization for user ${interaction.user.tag}`);
          
          const tikTokAuthResponse = await axios.get(
            `http://api.bemomentiq.com/v1/tiktok/auth/discord-user-auth-verification/?discord_id=${interaction.user.id}`,
            { timeout: 3000 }
          );
          
          console.log('TikTok auth verification response:', tikTokAuthResponse.data);
          
          // If the API returns a URL, the user needs to authenticate
          if (tikTokAuthResponse.data.success && tikTokAuthResponse.data.data && tikTokAuthResponse.data.data.startsWith('https://')) {
            // Send the auth URL to the user
            const authUrl = tikTokAuthResponse.data.data;
            
            // Create button for TikTok auth
            const authRow = new ActionRowBuilder().addComponents(
              new ButtonBuilder()
                .setLabel("Authenticate with TikTok")
                .setStyle(ButtonStyle.Link)
                .setURL(authUrl)
            );
            
            await interaction.editReply({
              content: "We weren't able to verify your TikTok authorization.\nPlease complete the verification using this link:",
              components: [authRow]
            });
            return;
          }
          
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
          await interaction.editReply({
            content: url 
              ? `Are you sure you want to add to your showcase and request sample?` 
              : `Are you sure you want to proceed with ${baseCustomId}?`,
            components: [confirmRow]
          });
        } catch (error) {
          console.error('Error handling button interaction:', error);
          
          // Try to respond to the user if possible
          if (!interaction.replied && !interaction.deferred) {
            await interaction.reply({ 
              content: 'There was an error processing your request.', 
              ephemeral: true 
            });
          } else if (interaction.deferred) {
            await interaction.editReply({
              content: 'There was an error processing your request.'
            });
          }
        }
      }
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
      buttons,
      products: productsData // Rename to avoid shadowing the global variable
    } = req.body;

    // Log the request for debugging
    console.log('Received create-embed request:');
    console.log('- Buttons:', buttons);
    console.log('- Products:', productsData); // Use the renamed variable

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

    // Update the global products variable
    products = productsData || [];
    
    // Create and send embed to Discord
    const embed = await createAndSendEmbed(
      channelId,
      title,
      description,
      imageUrl,
      thumbnailUrl,
      color,
      fields,
      buttons,
      productsData // Pass the renamed variable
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
  buttons = [],
  productsData = []
) {
  try {
    // Store products globally so they can be accessed by interaction handlers
    products = productsData;
    
    // Log the channel ID for debugging
    console.log(`Attempting to fetch channel with ID: ${channelId}`);
    console.log(`Products received:`, products);

    // Check if the channel ID is valid
    if (!channelId || typeof channelId !== 'string' && typeof channelId !== 'number') {
      throw new Error(`Invalid channel ID format: ${channelId}`);
    }

    const channel = await client.channels.fetch(channelId);

    if (!channel) {
      throw new Error(`Channel not found with ID: ${channelId}`);
    }

    console.log(`Successfully fetched channel: ${channel.name} (${channel.id}), type: ${channel.type}`);

    // Store product images if available
    productImages = products.map(product => product.imageUrl).filter(Boolean);
    console.log(`Product images:`, productImages);

    // Create the main embed
    const mainEmbed = new EmbedBuilder()
      .setTitle(title)
      .setDescription(description)
      .setColor(color || 0x00b4db);

    // Use first product image as main image if available, otherwise use provided imageUrl
    if (productImages.length > 0) {
      mainEmbed.setImage(productImages[0]);
    } else if (imageUrl) {
      mainEmbed.setImage(imageUrl);
    }

    if (thumbnailUrl) mainEmbed.setThumbnail(thumbnailUrl);

    // Create product fields for the main embed (limit to 6 products per embed)
    const productFields = products.slice(0, 6).map((product, index) => {
      // Create a short description from product details
      let valueText = product.description ? 
        product.description.substring(0, 50) + (product.description.length > 50 ? '...' : '') : 
        'No description available';
        
      return {
        name: `P${index + 1}: ${product.name || 'Product ' + (index + 1)}`,
        value: valueText,
        inline: true
      };
    });

    // Add product fields to main embed if available
    if (productFields.length > 0) {
      mainEmbed.addFields(productFields);
    }
    
    // Add regular fields if provided
    if (fields && fields.length > 0) {
      fields.forEach(field => {
        if (field.name && field.value) {
          mainEmbed.addFields({
            name: field.name,
            value: field.value,
            inline: field.inline || false
          });
        }
      });
    }

    // Set footer with image gallery info if multiple images
    if (productImages.length > 1) {
      mainEmbed.setFooter({ 
        text: `${title} • Image 1/${productImages.length} • Click arrows to browse` 
      });
    }

    // Create components array for all button rows
    const components = [];
    
    // Add image navigation buttons if multiple images
    if (productImages.length > 1) {
      const galleryButtons = new ActionRowBuilder().addComponents(
        new ButtonBuilder()
          .setLabel("◀️ Previous")
          .setStyle(ButtonStyle.Secondary)
          .setCustomId(`prev_image:0`)
          .setDisabled(true),
        new ButtonBuilder()
          .setLabel("Next ▶️")
          .setStyle(ButtonStyle.Secondary)
          .setCustomId(`next_image:0`)
          .setDisabled(false)
      );
      components.push(galleryButtons);
    }
    
    // Add product detail buttons (up to 5 per row, max 2 rows)
    if (products.length > 0) {
      const detailButtons1 = new ActionRowBuilder();
      const detailButtons2 = new ActionRowBuilder();
      
      products.forEach((product, index) => {
        const button = new ButtonBuilder()
          .setLabel(`P${index + 1} Details`)
          .setStyle(ButtonStyle.Secondary)
          .setCustomId(`product_details:${index}`);
          
        if (index < 5) {
          detailButtons1.addComponents(button);
        } else if (index < 10) {
          detailButtons2.addComponents(button);
        }
      });
      
      if (detailButtons1.components.length > 0) components.push(detailButtons1);
      if (detailButtons2.components.length > 0) components.push(detailButtons2);
    }

    // Create buttons if provided
    if (buttons && buttons.length > 0) {
      const actionRow = new ActionRowBuilder();
      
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
      
      if (actionRow.components.length > 0) {
        components.push(actionRow);
      }
    }

    let message;
    const messageOptions = { embeds: [mainEmbed] };
    
    // Only add components if we have any
    if (components.length > 0) {
      messageOptions.components = components;
    }

    // Check if it's a forum channel
    if (channel.type === 15) { // 15 is the channel type for forum channels
      // For forum channels, create a thread
      const thread = await channel.threads.create({
        name: title,
        message: {
          content: description.substring(0, 100) + "...",
          embeds: [mainEmbed],
          components: components
        },
        reason: "Created via admin API"
      });

      console.log(`Created forum thread: ${thread.name} (${thread.id})`);
      message = await thread.fetchStarterMessage();
    } else if (channel.isTextBased()) {
      // For regular text channels
      console.log('Sending message with options:', JSON.stringify(messageOptions, null, 2).substring(0, 500) + '...'); // Debug
      message = await channel.send(messageOptions);
      console.log('Message sent successfully with ID:', message.id); // Debug
    } else {
      throw new Error(`Channel with ID ${channelId} cannot receive messages`);
    }

    // Set up collector for button interactions
    if (message && (productImages.length > 1 || products.length > 0)) {
      const collector = message.createMessageComponentCollector({ 
        time: 3600000 // Collect for 1 hour
      });
      
      // Store user-specific image indexes
      const userImageIndexes = new Map();
      
      collector.on('collect', async (interaction) => {
        const customId = interaction.customId;
        
        // Handle image navigation
        if (customId.startsWith('prev_image:') || customId.startsWith('next_image:')) {
          const currentIndex = parseInt(customId.split(':')[1]);
          let userIndex = userImageIndexes.get(interaction.user.id) || currentIndex;
          
          if (customId.startsWith('prev_image:')) {
            userIndex = Math.max(0, userIndex - 1);
          } else {
            userIndex = Math.min(productImages.length - 1, userIndex + 1);
          }
          
          // Save the user's current index
          userImageIndexes.set(interaction.user.id, userIndex);
          
          // Create updated embed with user's current image
          const updatedEmbed = new EmbedBuilder()
            .setTitle(title)
            .setDescription(description)
            .setImage(productImages[userIndex])
            .setThumbnail(thumbnailUrl)
            .setColor(color || 0x00b4db)
            .addFields(productFields)
            .setFooter({ 
              text: `${title} • Image ${userIndex + 1}/${productImages.length} • Viewed by ${interaction.user.username}` 
            });
          
          // Updated navigation buttons based on user's position
          const updatedGalleryButtons = new ActionRowBuilder().addComponents(
            new ButtonBuilder()
              .setLabel("◀️ Previous")
              .setStyle(ButtonStyle.Secondary)
              .setCustomId(`prev_image:${userIndex}`)
              .setDisabled(userIndex === 0),
            new ButtonBuilder()
              .setLabel("Next ▶️")
              .setStyle(ButtonStyle.Secondary)
              .setCustomId(`next_image:${userIndex}`)
              .setDisabled(userIndex === productImages.length - 1)
          );
          
          // Create updated components array
          const updatedComponents = [updatedGalleryButtons];
          if (components.length > 1) {
            // Add all other component rows except the first one (gallery buttons)
            updatedComponents.push(...components.slice(1));
          }
          
          // Respond with ephemeral message showing user's current view
          await interaction.reply({
            embeds: [updatedEmbed],
            components: updatedComponents,
            ephemeral: true
          });
        } 
        // Handle product details
        else if (customId.startsWith('product_details:')) {
          const productIndex = parseInt(customId.split(':')[1]);
          const product = products[productIndex];
          
          if (!product) {
            await interaction.reply({ 
              content: "Product information not available.", 
              ephemeral: true 
            });
            return;
          }
          
          // Create modal with product details
          const modal = new ModalBuilder()
            .setCustomId(`product_modal:${productIndex}`)
            .setTitle(`${product.name || `Product ${productIndex+1}`} Details`);
          
          // Add product information to modal
          const descriptionInput = new TextInputBuilder()
            .setCustomId('description')
            .setLabel('Product Description')
            .setStyle(TextInputStyle.Paragraph)
            .setValue(product.description || 'No description available')
            .setRequired(false);
          
          const priceInput = new TextInputBuilder()
            .setCustomId('price')
            .setLabel('Price & Commission')
            .setStyle(TextInputStyle.Short)
            .setValue(`Price: ${product.price || 'N/A'} | Commission: ${product.commission || 'N/A'}`)
            .setRequired(false);
          
          const statsInput = new TextInputBuilder()
            .setCustomId('stats')
            .setLabel('Product Stats')
            .setStyle(TextInputStyle.Short)
            .setValue(`Rating: ${product.rating ? '⭐' + product.rating : 'N/A'} | Sold: ${product.sold ? product.sold + '+ units' : 'N/A'}`)
            .setRequired(false);
          
          // Add inputs to modal
          modal.addComponents(
            new ActionRowBuilder().addComponents(descriptionInput),
            new ActionRowBuilder().addComponents(priceInput),
            new ActionRowBuilder().addComponents(statsInput)
          );
          
          // Show the modal
          await interaction.showModal(modal);
          return; // Important: return here to prevent further execution
        }
        // Handle other button interactions
        else if (customId.includes('|url:')) {
          // Extract URL from customId
          const url = customId.split('|url:')[1];
          await interaction.reply({ 
            content: `Opening link: ${url}`, 
            ephemeral: true 
          });
        } else {
          // Handle other custom buttons
          await interaction.reply({ 
            content: `Button clicked: ${customId}`, 
            ephemeral: true 
          });
        }
      });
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
