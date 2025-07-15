const { Client, GatewayIntentBits, EmbedBuilder, ActionRowBuilder, ButtonBuilder, ButtonStyle, ChannelType, ModalBuilder, TextInputBuilder, TextInputStyle } = require('discord.js');
require('dotenv').config();
const axios = require('axios');

const client = new Client({
    intents: [
        GatewayIntentBits.Guilds,
        GatewayIntentBits.GuildMessages,
        GatewayIntentBits.MessageContent,
    ],
});

client.once('ready', async () => {
    console.log(`Bot logged in as ${client.user.tag}`);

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
