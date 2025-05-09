const { Client, GatewayIntentBits, EmbedBuilder, ActionRowBuilder, ButtonBuilder, ButtonStyle } = require('discord.js');
require('dotenv').config();

const client = new Client({ intents: [GatewayIntentBits.Guilds, GatewayIntentBits.GuildMessages] });

client.once('ready', async () => {
    console.log(`Bot logged in as ${client.user.tag}`);

    const channel = await client.channels.fetch(process.env.CHANNEL_ID);

    const embed = new EmbedBuilder()
        .setTitle("🌿 BetterAlt Premium Supplements")
        .setDescription("### 🧠 Original Pure Shilajit\nNatural supplement to enhance energy, mental clarity, and overall wellness.\n\n💎 **Premium Quality** • 🌿 **100% Natural** • ✨ **Lab Tested**\n\n📊 **Affiliate Commission:** `25%`")
        .setImage("https://p19-oec-ttp.tiktokcdn-us.com/tos-useast5-i-omjb5zjo8w-tx/003a084215e44d44a0e0e7b4dd11c9a0~tplv-omjb5zjo8w-resize-jpeg:300:300.jpeg")
        .setColor(0x00b4db)
        .addFields(
            { name: "📦 Request Free Sample", value: "Get your sample [here](https://affiliate-us.tiktok.com/api/v1/share/AJ5CyVhknRXv)", inline: true },
            { name: "🛍️ TikTok Shop", value: "Visit our [store](https://vt.tiktok.com/ZTjwnbND/)", inline: true }
        )
        .setFooter({ text: "BetterAlt • Premium Health Supplements" });

    const port = process.env.PORT || 53134;
    const buttons = new ActionRowBuilder().addComponents(
        new ButtonBuilder()
            .setLabel("📦 Get Free Sample")
            .setStyle(ButtonStyle.Link)
            .setURL(`http://localhost:${port}/?source=sample`),
        new ButtonBuilder()
            .setLabel("🛍️ Shop Now")
            .setStyle(ButtonStyle.Link)
            .setURL(`http://localhost:${port}/?source=shop`)
    );
    await channel.send({ embeds: [embed], components: [buttons] });

    console.log('Embed posted!');
});

client.login(process.env.DISCORD_TOKEN);
