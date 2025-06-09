const { Client, GatewayIntentBits, EmbedBuilder, ActionRowBuilder, ButtonBuilder, ButtonStyle } = require('discord.js');
require('dotenv').config();

const client = new Client({ intents: [GatewayIntentBits.Guilds, GatewayIntentBits.GuildMessages] });

client.once('ready', async () => {
    console.log(`Bot logged in as ${client.user.tag}`);

    const channel = await client.channels.fetch(process.env.CHANNEL_ID);

    const embed = new EmbedBuilder()
        .setTitle("🌿 BetterAlt Premium Supplements")
        .setDescription("💎 **Premium Quality** • 🌿 **100% Natural**")
        .setThumbnail("https://p19-oec-ttp.tiktokcdn-us.com/tos-useast5-i-omjb5zjo8w-tx/003a084215e44d44a0e0e7b4dd11c9a0~tplv-omjb5zjo8w-resize-jpeg:300:300.jpeg")
        .setColor(0x02b4db)
        .addFields(
            { name: "P1: $29.99", value: "💵 $7.50 (25%)", inline: true },
        )
        .setFooter({ text: "BetterAlt • Premium Health Supplements" });

    const buttons = new ActionRowBuilder().addComponents(
        new ButtonBuilder()
            .setLabel("📦 Get Free Sample")
            .setStyle(ButtonStyle.Primary)
            .setCustomId("get_free_sample"),
        new ButtonBuilder()
            .setLabel("🛍️ Shop Now")
            .setStyle(ButtonStyle.Primary)
            .setCustomId("shop_now")
    );
    await channel.send({ embeds: [embed], components: [buttons] });

    console.log('Embed posted!');
});

client.login(process.env.DISCORD_TOKEN);
