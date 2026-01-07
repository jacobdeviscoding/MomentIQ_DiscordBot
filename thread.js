<<<<<<< HEAD
const { Client, GatewayIntentBits, EmbedBuilder, ActionRowBuilder, ButtonBuilder, ButtonStyle, ChannelType, ModalBuilder, TextInputBuilder, TextInputStyle } = require('discord.js');
require('dotenv').config();
const axios = require('axios');
=======
>>>>>>> 141b001af1bd4d67336245bb093f10a2fff608b6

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

      // Handle confirmation buttons (yes/no)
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

      // Handle regular buttons (not confirmation buttons)
      if (interaction.isButton() && !interaction.customId.startsWith('yes_') && !interaction.customId.startsWith('no_')) {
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

<<<<<<< HEAD
    const channel = await client.channels.fetch('1362553500806152232');

    if (!channel || !channel.isTextBased()) {
        console.error('The provided channel is not a text channel or does not exist.');
        return;
    }

    // Product details with all information
    const productDetails = [
        {
            name: "Premium Shilajit",
            price: "$39.99",
            commission: "$10.00 (25%)",
            rating: "4.8",
            sold: 850,
            description: "Original Pure Shilajit — Energy, focus, and wellness boost. 100% natural and lab-tested for purity. Contains 85+ minerals and fulvic acid for optimal absorption."
        },
        {
            name: "Organic Ashwagandha",
            price: "$29.99",
            commission: "$7.50 (25%)",
            rating: "4.7",
            sold: 1200,
            description: "Premium Organic Ashwagandha — Stress relief and immune support. Our KSM-66 extract is the highest concentration full-spectrum extract available, with extensive clinical trials."
        },
        {
            name: "Lion's Mane Mushroom",
            price: "$34.99",
            commission: "$8.75 (25%)",
            rating: "4.9",
            sold: 950,
            description: "Cognitive enhancement and nerve regeneration. Our dual-extracted formula ensures maximum bioavailability of both beta-glucans and triterpenes for optimal brain health."
        },
        {
            name: "Probiotics Complex",
            price: "$32.99",
            commission: "$8.25 (25%)",
            rating: "4.6",
            sold: 1100,
            description: "Advanced Probiotics — Gut health and immune support. Contains 50 billion CFU and 15 diverse strains with delayed-release technology for optimal effectiveness."
        },
        {
            name: "Turmeric Curcumin",
            price: "$27.99",
            commission: "$7.00 (25%)",
            rating: "4.7",
            sold: 980,
            description: "Premium Turmeric Curcumin — Joint health and anti-inflammatory support. Enhanced with BioPerine for maximum absorption and effectiveness."
        },
        {
            name: "Vitamin D3+K2",
            price: "$24.99",
            commission: "$6.25 (25%)",
            rating: "4.9",
            sold: 1500,
            description: "Essential Vitamin D3+K2 — Bone health and immune support. Our MK-7 form of K2 ensures optimal calcium absorption and cardiovascular health support."
        }
    ];

    // Store product images from TikTok
    const productImages = [
        "https://www.shutterstock.com/shutterstock/photos/2587578947/display_1500/stock-photo-young-adult-woman-asia-people-live-stream-vlog-talk-old-used-shirt-second-hand-sell-go-green-happy-2587578947.jpg",
        "https://www.shutterstock.com/shutterstock/photos/2289125611/display_1500/stock-photo-sme-owner-go-green-net-zero-retail-store-live-stream-talk-on-phone-showing-eco-care-plastic-free-2289125611.jpg",
        "https://www.shutterstock.com/shutterstock/photos/2070498956/display_1500/stock-photo--asia-vlogger-woman-influencer-2070498956.jpg",
        "https://www.shutterstock.com/shutterstock/photos/2258138507/display_1500/stock-photo-sme-owner-go-green-net-zero-retail-store-live-stream-talk-on-phone-showing-eco-care-plastic-free-2258138507.jpg",
        "https://www.shutterstock.com/shutterstock/photos/2070498902/display_1500/stock-photo--asia-vlogger-woman-influencer-2070498902.jpg",
        "https://www.shutterstock.com/shutterstock/photos/2568526591/display_1500/stock-photo-asia-girl-vlogger-youtuber-influencer-review-eco-friendly-reuse-product-glass-box-bottle-mesh-bag-2568526591.jpg"
    ];

    // Create fields for products
    const productFields = productDetails.map((product, index) => {
        let valueText = `💵 ${product.commission} ⭐${product.rating}`;
        if (product.sold >= 1000) {
            valueText += ` 📦${(product.sold / 1000).toFixed(1)}k+`;
        }

        return {
            name: `P${index + 1}: ${product.price}`,
            value: valueText,
            inline: true
        };
    });

    // Create a main embed with company info, product fields, and main product image
    const mainEmbed = new EmbedBuilder()
        .setTitle("🌿 BetterAlt Premium Supplements")
        .setColor(0x00b4db)
        .setDescription("💎 **Premium Quality** • 🌿 **100% Natural** • ✨ **Lab Tested**\n\n**Affiliate Commission:** `25%` on all products")
        .setThumbnail("https://api.ellecanada.com/app/uploads/2023/03/tiktok-viral-beauty.png") // Company logo
        .setImage(productImages[0]) // Main product image
        .setURL('https://betteralt.com/gallery') // URL for gallery grouping
        .addFields(productFields)
        .setFooter({ text: "Click on the image to view all products" });

    // Create hidden image embeds for the gallery (these will be visible when clicking the main image)
    const imageEmbed2 = new EmbedBuilder()
        .setURL('https://betteralt.com/gallery') // Same URL to group with main embed
        .setTitle(`2️⃣ ${productDetails[1].name} - ${productDetails[1].price}`)
        .setDescription(`💵 ${productDetails[1].commission} | ⭐${productDetails[1].rating} | 📦${(productDetails[1].sold / 1000).toFixed(1)}k+`)
        .setImage(productImages[1])
        .setColor(0x00b4db);

    const imageEmbed3 = new EmbedBuilder()
        .setURL('https://betteralt.com/gallery')
        .setTitle(`3️⃣ ${productDetails[2].name} - ${productDetails[2].price}`)
        .setDescription(`💵 ${productDetails[2].commission} | ⭐${productDetails[2].rating}`)
        .setImage(productImages[2])
        .setColor(0x00b4db);

    const imageEmbed4 = new EmbedBuilder()
        .setURL('https://betteralt.com/gallery')
        .setTitle(`4️⃣ ${productDetails[3].name} - ${productDetails[3].price}`)
        .setDescription(`💵 ${productDetails[3].commission} | ⭐${productDetails[3].rating} | 📦${(productDetails[3].sold / 1000).toFixed(1)}k+`)
        .setImage(productImages[3])
        .setColor(0x00b4db);

    const imageEmbed5 = new EmbedBuilder()
        .setURL('https://betteralt.com/gallery')
        .setTitle(`5️⃣ ${productDetails[4].name} - ${productDetails[4].price}`)
        .setDescription(`💵 ${productDetails[4].commission} | ⭐${productDetails[4].rating}`)
        .setImage(productImages[4])
        .setColor(0x00b4db);

    const imageEmbed6 = new EmbedBuilder()
        .setURL('https://betteralt.com/gallery')
        .setTitle(`6️⃣ ${productDetails[5].name} - ${productDetails[5].price}`)
        .setDescription(`💵 ${productDetails[5].commission} | ⭐${productDetails[5].rating} | 📦${(productDetails[5].sold / 1000).toFixed(1)}k+`)
        .setImage(productImages[5])
        .setColor(0x00b4db);

    // Product buttons
    const productButtons = new ActionRowBuilder().addComponents(
        new ButtonBuilder()
            .setLabel(`1️⃣ ${productDetails[0].name} - ${productDetails[0].price}`)
            .setStyle(ButtonStyle.Secondary)
            .setCustomId("product_1"),
        new ButtonBuilder()
            .setLabel(`2️⃣ ${productDetails[1].name} - ${productDetails[1].price}`)
            .setStyle(ButtonStyle.Secondary)
            .setCustomId("product_2"),
        new ButtonBuilder()
            .setLabel(`3️⃣ ${productDetails[2].name} - ${productDetails[2].price}`)
            .setStyle(ButtonStyle.Secondary)
            .setCustomId("product_3")
    );

    const productButtons2 = new ActionRowBuilder().addComponents(
        new ButtonBuilder()
            .setLabel(`4️⃣ ${productDetails[3].name} - ${productDetails[3].price}`)
            .setStyle(ButtonStyle.Secondary)
            .setCustomId("product_4"),
        new ButtonBuilder()
            .setLabel(`5️⃣ ${productDetails[4].name} - ${productDetails[4].price}`)
            .setStyle(ButtonStyle.Secondary)
            .setCustomId("product_5"),
        new ButtonBuilder()
            .setLabel(`6️⃣ ${productDetails[5].name} - ${productDetails[5].price}`)
            .setStyle(ButtonStyle.Secondary)
            .setCustomId("product_6")
    );

    // Send the message with all embeds to the text channel
    const message = await channel.send({
        content: "**Boost energy. Enhance focus. Feel better.** Discover our premium supplement collection!",
        embeds: [mainEmbed, imageEmbed2, imageEmbed3, imageEmbed4, imageEmbed5, imageEmbed6],
        components: [productButtons, productButtons2],
    });

    console.log(`Message sent to channel: ${channel.name}`);

    // Set up interaction handler for product buttons
    client.on('interactionCreate', async interaction => {
        if (!interaction.isButton()) return;
        
        if (interaction.customId.startsWith('product_')) {
            const productIndex = parseInt(interaction.customId.split('_')[1]) - 1;
            const product = productDetails[productIndex];
            
            // Create a modal with product details
            const modal = new ModalBuilder()
                .setCustomId(`product_modal_${productIndex + 1}`)
                .setTitle(`${product.name} - ${product.price}`);
            
            // Add product information to modal
            const descriptionInput = new TextInputBuilder()
                .setCustomId('description')
                .setLabel('Product Description')
                .setStyle(TextInputStyle.Paragraph)
                .setValue(product.description)
                .setRequired(false);
            
            const priceInput = new TextInputBuilder()
                .setCustomId('price')
                .setLabel('Price & Commission')
                .setStyle(TextInputStyle.Short)
                .setValue(`Price: ${product.price} | Commission: ${product.commission}`)
                .setRequired(false);
            
            const statsInput = new TextInputBuilder()
                .setCustomId('stats')
                .setLabel('Product Stats')
                .setStyle(TextInputStyle.Short)
                .setValue(`Rating: ⭐${product.rating} | Sold: ${product.sold}+ units`)
                .setRequired(false);
            
            // Add inputs to modal
            modal.addComponents(
                new ActionRowBuilder().addComponents(descriptionInput),
                new ActionRowBuilder().addComponents(priceInput),
                new ActionRowBuilder().addComponents(statsInput)
            );
            
            // Show the modal
            await interaction.showModal(modal);
        }
    });

    // Add a new handler for modal submissions
    client.on('interactionCreate', async interaction => {
        if (!interaction.isModalSubmit()) return;

        if (interaction.customId.startsWith('product_modal_')) {
            const productIndex = parseInt(interaction.customId.split('_')[2]) - 1;
            const product = productDetails[productIndex];

            // Log user information for tracking
            console.log(`🔍 Modal submitted by user: ${interaction.user.id} (${interaction.user.tag})`);
            console.log(`📦 Product: ${product.name} (Index: ${productIndex})`);
            console.log(`⏰ Timestamp: ${new Date().toISOString()}`);

            // Defer the reply to prevent timeout
            await interaction.deferReply({ ephemeral: true });

            try {
                console.log(`🔐 Verifying TikTok authorization for user ${interaction.user.id}`);

                // Check if user is authenticated with TikTok
                const tikTokAuthResponse = await axios.get(
                    `http://api.bemomentiq.com/v1/tiktok/auth/discord-user-auth-verification/?discord_id=${interaction.user.id}`,
                    { timeout: 3000 }
                );

                console.log('✅ TikTok auth verification response:', tikTokAuthResponse.data);

                // If the API returns a URL, the user needs to authenticate
                if (tikTokAuthResponse.data.success && tikTokAuthResponse.data.data && tikTokAuthResponse.data.data.startsWith('https://')) {
                    console.log(`❌ User ${interaction.user.id} needs to authenticate with TikTok`);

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
                        content: `Hi ${interaction.user.username}! You need to authenticate with TikTok before requesting a sample:`,
                        components: [authRow]
                    });
                    return;
                }

                console.log(`✅ User ${interaction.user.id} is authenticated with TikTok`);

                // User is verified, show confirmation
                const confirmRow = new ActionRowBuilder().addComponents(
                    new ButtonBuilder()
                        .setCustomId(`request_sample_${productIndex}_${interaction.user.id}`) // Include user ID for extra security
                        .setLabel('Request Sample')
                        .setStyle(ButtonStyle.Success),
                    new ButtonBuilder()
                        .setCustomId('cancel_request')
                        .setLabel('Cancel')
                        .setStyle(ButtonStyle.Secondary)
                );

                await interaction.editReply({
                    content: `Hi ${interaction.user.username}! Would you like to request a sample of **${product.name}**?`,
                    components: [confirmRow]
                });

            } catch (authError) {
                console.error(`❌ Error verifying TikTok authorization for user ${interaction.user.id}:`, authError);
                await interaction.editReply({
                    content: 'There was an error processing your request. Please try again later.'
                });
            }
        }
    });

    // Handle the request sample and cancel buttons
    client.on('interactionCreate', async interaction => {
        if (!interaction.isButton()) return;

        if (interaction.customId.startsWith('request_sample_')) {
            const parts = interaction.customId.split('_');
            const productIndex = parseInt(parts[2]);
            const expectedUserId = parts[3]; // User ID from custom ID
            const actualUserId = interaction.user.id; // User ID from interaction
            const product = productDetails[productIndex];

            console.log(`🎯 Sample request button clicked by user: ${interaction.user.id} (${interaction.user.tag})`);
            console.log(`📦 Product: ${product.name} (Index: ${productIndex})`);
            console.log(`🔐 Expected User ID: ${expectedUserId}, Actual User ID: ${actualUserId}`);
            console.log(`⏰ Timestamp: ${new Date().toISOString()}`);

            // Verify user ID matches (security check)
            if (expectedUserId !== actualUserId) {
                console.error(`❌ Security error: User ID mismatch! Expected: ${expectedUserId}, Actual: ${actualUserId}`);
                await interaction.reply({
                    content: 'Security error: User mismatch detected. Please try again.',
                    ephemeral: true
                });
                return;
            }

            // First, acknowledge the interaction to prevent timeout
            await interaction.deferUpdate();

            try {
                console.log(`🔐 Processing sample request for verified user ${interaction.user.id}, product: ${product.name}`);

                // Call API to process the sample request (user is already verified from modal submission)
                const showcaseResponse = await axios.post(
                    `http://api.bemomentiq.com/v1/tiktok/creator/add-to-showcase/`,
                    {
                        add_type: "PRODUCT_ID",
                        product_ids: [product.name], // Using product name as ID
                        discord_id: interaction.user.id
                    },
                    {
                        headers: { 'Content-Type': 'application/json' },
                        timeout: 5000
                    }
                );

                console.log('✅ Sample request API response:', showcaseResponse.data);

                // Check if the request was successful
                if (showcaseResponse.data.success) {
                    console.log(`✅ Sample request successful for user ${interaction.user.id}, product: ${product.name}`);
                    await interaction.editReply({
                        content: `✅ Your sample request for **${product.name}** has been submitted! We'll process your request and contact you soon.`,
                        components: []
                    });
                } else {
                    console.log(`❌ Sample request failed for user ${interaction.user.id}: ${showcaseResponse.data.message || 'Unknown error'}`);
                    await interaction.editReply({
                        content: `❌ Failed to process sample request: ${showcaseResponse.data.message || 'Unknown error'}`,
                        components: []
                    });
                }
            } catch (requestError) {
                console.error(`❌ Error processing sample request for user ${interaction.user.id}:`, requestError);
                await interaction.editReply({
                    content: `❌ Failed to process your sample request. Please try again later.`,
                    components: []
                });
            }
        }
        
        if (interaction.customId === 'cancel_request') {
            await interaction.update({
                content: 'Request cancelled.',
                components: [],
                ephemeral: true
            });
        }
    });
});

// Helper functions for product details
function getProductDetails(productNumber) {
    const products = {
        "1": {
            title: "🧠 Original Pure Shilajit",
            description: "Energy, focus, and wellness boost. 100% natural and lab-tested for purity. Contains 85+ minerals and fulvic acid for optimal absorption.",
            image: "https://picsum.photos/500/300"
        },
        "2": {
            title: "🌱 Organic Ashwagandha",
            description: "Premium Organic Ashwagandha — Stress relief and immune support. Our KSM-66 extract is the highest concentration full-spectrum extract available.",
            image: "https://picsum.photos/500/300"
        },
        "3": {
            title: "🍄 Lion's Mane Mushroom",
            description: "Cognitive enhancement and nerve regeneration. Our dual-extracted formula ensures maximum bioavailability of both beta-glucans and triterpenes.",
            image: "https://picsum.photos/500/300"
        },
        "4": {
            title: "🌿 Probiotics Complex",
            description: "Advanced Probiotics — Gut health and immune support. Contains 50 billion CFU and 15 diverse strains with delayed-release technology.",
            image: "https://picsum.photos/500/300"
        },
        "5": {
            title: "🌶️ Turmeric Curcumin",
            description: "Premium Turmeric Curcumin — Joint health and anti-inflammatory support. Enhanced with BioPerine for maximum absorption and effectiveness.",
            image: "https://picsum.photos/500/300"
        },
        "6": {
            title: "💊 Vitamin D3+K2",
            description: "Essential Vitamin D3+K2 — Bone health and immune support. Our MK-7 form of K2 ensures optimal calcium absorption and cardiovascular health.",
            image: "https://picsum.photos/500/300"
        }
    };
    
    return products[productNumber] || {
        title: "Product Not Found",
        description: "Product details unavailable",
        image: "https://picsum.photos/500/300"
    };
}

function getProductBenefits(productNumber) {
    const benefits = {
        "1": "Energy boost • Mental clarity • Immune support • Anti-aging",
        "2": "Stress relief • Better sleep • Hormone balance • Immunity",
        "3": "Brain health • Memory • Focus • Nerve regeneration",
        "4": "Gut health • Immune support • Digestion • Nutrient absorption",
        "5": "Joint health • Anti-inflammatory • Antioxidant • Heart health",
        "6": "Bone strength • Immune function • Heart health • Mood support"
    };
    
    return benefits[productNumber] || "Benefits information unavailable";
}

function getProductPrice(productNumber) {
    const prices = {
        "1": "39.99",
        "2": "29.99",
        "3": "34.99",
        "4": "32.99",
        "5": "27.99",
        "6": "24.99"
    };
    
    return prices[productNumber] || "Price unavailable";
}

// Store product images
const productImages = [
    "https://picsum.photos/500/300?random=1", // Shilajit
    "https://picsum.photos/500/300?random=2", // Ashwagandha
    "https://picsum.photos/500/300?random=3", // Lion's Mane
    "https://picsum.photos/500/300?random=4", // Probiotics
    "https://picsum.photos/500/300?random=5", // Turmeric
    "https://picsum.photos/500/300?random=6"  // Vitamin D3+K2
];

client.login(process.env.DISCORD_TOKEN);
=======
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
      products // Add products parameter
    } = req.body;

    // Log the request for debugging
    console.log('Received create-embed request:');
    console.log('- Buttons:', buttons);
    console.log('- Products:', products); // Add this to debug products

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
      buttons,
      products // Pass products to the function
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
  products = []
) {
  try {
    // Log the channel ID for debugging
    console.log(`Attempting to fetch channel with ID: ${channelId}`);
    console.log(`Products received:`, products); // Debug products

    // Check if the channel ID is valid
    if (!channelId || typeof channelId !== 'string' && typeof channelId !== 'number') {
      throw new Error(`Invalid channel ID format: ${channelId}`);
    }

    const channel = await client.channels.fetch(channelId);

    if (!channel) {
      throw new Error(`Channel not found with ID: ${channelId}`);
    }

    console.log(`Successfully fetched channel: ${channel.name} (${channel.id}), type: ${channel.type}`);

    // Create the main embed
    const mainEmbed = new EmbedBuilder()
      .setTitle(title)
      .setDescription(description)
      .setColor(color || 0x00b4db);

    if (imageUrl) mainEmbed.setImage(imageUrl);
    if (thumbnailUrl) mainEmbed.setThumbnail(thumbnailUrl);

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

    // Create product embeds if provided
    const productEmbeds = [];
    if (products && products.length > 0) {
      console.log(`Creating ${products.length} product embeds`); // Debug

      products.forEach((product, index) => {
        console.log(`Processing product ${index + 1}:`, product); // Debug

        if (product.name && product.description && product.imageUrl) {
          const productEmbed = new EmbedBuilder()
            .setTitle(product.name)
            .setDescription(product.description)
            .setThumbnail(product.imageUrl) // Changed from setImage to setThumbnail
            .setColor(color || 0x00b4db);

          productEmbeds.push(productEmbed);
          console.log(`Added product embed for ${product.name}`); // Debug
        } else {
          console.warn(`Product ${index + 1} is missing required fields`); // Debug
        }
      });
    } else {
      console.log('No products provided or products array is empty'); // Debug
    }

    // Create buttons if provided
    const actionRow = new ActionRowBuilder();
    if (buttons && buttons.length > 0) {
      buttons.forEach(button => {
        if (!button.label) {
          console.warn('Button missing label, skipping');
          return;
        }

        // Get the combined affiliateLink_productId or fallback to affiliateLink
        let customId = (button.affiliateLink && button.productId)
          ? `${button.affiliateLink}_${button.productId}`
          : button.affiliateLink || button.customId;
        if (!customId) {
          console.warn('Button missing customId/affiliateLink, generating random ID');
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

    // Combine all embeds
    const allEmbeds = [mainEmbed, ...productEmbeds];
    console.log(`Sending ${allEmbeds.length} embeds in total`); // Debug

    // Check if it's a forum channel
    if (channel.type === 15) { // 15 is the channel type for forum channels
      // For forum channels, create a thread
      const thread = await channel.threads.create({
        name: title,
        message: {
          content: description.substring(0, 100) + "...",
          embeds: allEmbeds,
          components: actionRow.components.length > 0 ? [actionRow] : []
        },
        reason: "Created via admin API"
      });

      console.log(`Created forum thread: ${thread.name} (${thread.id})`);
      message = await thread.fetchStarterMessage();
    } else if (channel.isTextBased()) {
      // For regular text channels
      const messageOptions = {
        embeds: allEmbeds
      };

      // Only add components if we have any
      if (actionRow.components.length > 0) {
        messageOptions.components = [actionRow];
      }

      console.log('Sending message with options:', JSON.stringify(messageOptions, null, 2).substring(0, 500) + '...'); // Debug
      message = await channel.send(messageOptions);
      console.log('Message sent successfully with ID:', message.id); // Debug
    } else {
      throw new Error(`Channel with ID ${channelId} cannot receive messages`);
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
>>>>>>> 141b001af1bd4d67336245bb093f10a2fff608b6
