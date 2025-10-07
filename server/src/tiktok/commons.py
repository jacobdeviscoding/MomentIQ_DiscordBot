from django.conf import settings


def prepare_creator_auth_link(discord_id):
    return f"{settings.CREATOR_AUTH_WITH_APP_URL}?app_key={settings.APP_KEY}&state={discord_id}"


def prepare_partner_auth_link(discord_id):
    """
    Prepare TikTok Partner authorization link.

    Args:
        discord_id: Discord ID of the user

    Returns:
        str: Partner authorization URL
    """
    # Partner authorization URL: https://partner.us.tiktokshop.com/open/authorize?service_id=7498884683113563950
    partner_auth_url = "https://partner.us.tiktokshop.com/open/authorize"
    callback_url = "https://api.bemomentiq.com/v1/tiktok/auth/partner-callback/"
    return f"{partner_auth_url}?service_id={settings.APP_KEY}&state={discord_id}&redirect_uri={callback_url}"


def get_success_html():
    """Returns HTML content for successful authorization."""
    return """
    <!DOCTYPE html>
    <html lang="en">
    <head>
        <meta charset="UTF-8">
        <meta name="viewport" content="width=device-width, initial-scale=1.0">
        <title>Authorization Complete</title>
    </head>
    <body>
        <h1>Authorization Successful</h1>
        <p>You can close this tab.</p>
        <script>
            window.close();
            if (!window.closed) {
                document.body.innerHTML += "<p>If the tab does not close automatically, please close it manually.</p>";
            }
        </script>
    </body>
    </html>
    """


def get_failure_html(error_message):
    """Returns HTML content for failed authorization with the given error message."""
    return f"""
    <!DOCTYPE html>
    <html lang="en">
    <head>
        <meta charset="UTF-8">
        <meta name="viewport" content="width=device-width, initial-scale=1.0">
        <title>Authorization Failed</title>
    </head>
    <body>
        <h1>Authorization Failed</h1>
        <p style="color: red;">Error: {error_message}</p>
        <p>Please try again or contact support.</p>
    </body>
    </html>
    """
