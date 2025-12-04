"""
Discord OAuth2 handler for auto-linking TikTok accounts.
Allows users to connect their Discord account after TikTok authorization.
"""
import requests
from urllib.parse import urlencode
from django.conf import settings
from django.http import HttpResponse, HttpResponseRedirect
from rest_framework import status
from core.responses import ResponseMixin, Response
from core.logger import logger
from tiktok.commons import get_success_html, get_failure_html


class DiscordOAuthHandler(ResponseMixin):
    """Handle Discord OAuth2 flow for auto-linking."""
    
    DISCORD_API_URL = "https://discord.com/api/v10"
    DISCORD_OAUTH_URL = "https://discord.com/oauth2/authorize"
    DISCORD_TOKEN_URL = "https://discord.com/api/oauth2/token"
    
    def discord_oauth_start(self, request):
        """
        Start Discord OAuth2 flow.
        Redirects user to Discord authorization page.
        """
        auth_code = request.query_params.get("auth_code")
        
        if not auth_code:
            return Response(
                success=False,
                status_code=status.HTTP_400_BAD_REQUEST,
                errors="auth_code is required",
            )
        
        # Build Discord OAuth2 URL
        params = {
            "client_id": settings.DISCORD_CLIENT_ID,
            "redirect_uri": settings.DISCORD_OAUTH_REDIRECT_URI,
            "response_type": "code",
            "scope": "identify",  # We only need to identify the user
            "state": auth_code,  # Pass our auth_code as state to link later
        }
        
        oauth_url = f"{self.DISCORD_OAUTH_URL}?{urlencode(params)}"
        logger.info(f"🔗 Starting Discord OAuth for auth_code: {auth_code}")
        
        return HttpResponseRedirect(oauth_url)
    
    def discord_oauth_callback(self, request):
        """
        Handle Discord OAuth2 callback.
        Exchange code for token, get user info, and link accounts.
        """
        code = request.query_params.get("code")
        state = request.query_params.get("state")  # This is our auth_code
        error = request.query_params.get("error")
        
        if error:
            logger.warning(f"Discord OAuth error: {error}")
            html_content = get_failure_html("Discord authorization was cancelled or failed.")
            return HttpResponse(html_content, content_type="text/html")
        
        if not code or not state:
            html_content = get_failure_html("Missing authorization code or state.")
            return HttpResponse(html_content, content_type="text/html")
        
        try:
            # Exchange code for access token
            token_data = self._exchange_code_for_token(code)
            if not token_data:
                html_content = get_failure_html("Failed to get Discord access token.")
                return HttpResponse(html_content, content_type="text/html")
            
            access_token = token_data.get("access_token")
            
            # Get Discord user info
            user_info = self._get_discord_user(access_token)
            if not user_info:
                html_content = get_failure_html("Failed to get Discord user info.")
                return HttpResponse(html_content, content_type="text/html")
            
            discord_id = user_info.get("id")
            discord_username = user_info.get("username")
            
            logger.info(f"🎯 Discord OAuth successful: {discord_username} ({discord_id}) for auth_code: {state}")

            # Directly link the accounts without going through the link handler
            # This avoids issues with session expiration/usage
            from tiktok.models import AuthSession, TTCreator
            from core.models import User

            # Look up the auth session
            try:
                auth_session = AuthSession.objects.get(code=state.upper())
                logger.info(f"📋 Found auth session: code={auth_session.code}, used={auth_session.used}, creator={auth_session.creator}")
            except AuthSession.DoesNotExist:
                logger.error(f"❌ Auth session not found for code: {state}")
                html_content = get_failure_html(f"Authorization code not found: {state}")
                return HttpResponse(html_content, content_type="text/html")

            if not auth_session.creator:
                logger.error(f"❌ No creator linked to auth session: {state}")
                html_content = get_failure_html("No TikTok account linked to this code. Please complete TikTok authorization first.")
                return HttpResponse(html_content, content_type="text/html")

            creator = auth_session.creator

            # Get or create user for this Discord ID
            user, created = User.objects.get_or_create(
                discord_id=discord_id,
                defaults={"is_active": True}
            )
            logger.info(f"👤 User for Discord {discord_id}: created={created}, user_id={user.id}")

            # Check if this discord_id is already linked to another creator
            existing_creator = TTCreator.objects.filter(discord_id=user).exclude(id=creator.id).first()
            if existing_creator:
                logger.warning(f"⚠️ Discord {discord_id} already linked to @{existing_creator.username}")
                html_content = get_failure_html(f"Your Discord is already linked to TikTok account @{existing_creator.username}. Unauthorize first to link a new account.")
                return HttpResponse(html_content, content_type="text/html")

            # Update the creator to link to this Discord user
            old_temp_user = creator.discord_id
            creator.discord_id = user
            # Add @ prefix to discord username
            creator.discord_username = f"@{discord_username}" if not discord_username.startswith('@') else discord_username
            creator.save()
            logger.info(f"✅ Updated creator {creator.username}: discord_id={user.discord_id}, discord_username={creator.discord_username}")

            # Clean up temporary user if it was a pending user
            if old_temp_user and old_temp_user.discord_id and old_temp_user.discord_id.startswith("pending_"):
                old_temp_user.delete()
                logger.info(f"🗑️ Deleted temporary user: {old_temp_user.discord_id}")

            # Mark the session as used
            auth_session.used = True
            auth_session.save()

            logger.info(f"🎉 Successfully linked Discord {discord_id} ({discord_username}) to TikTok @{creator.username}")

            tiktok_username = creator.username
            html_content = self._get_success_html(discord_username, tiktok_username)
            
            return HttpResponse(html_content, content_type="text/html")
            
        except Exception as e:
            logger.error(f"Discord OAuth callback error: {e}")
            html_content = get_failure_html(f"An error occurred: {str(e)}")
            return HttpResponse(html_content, content_type="text/html")
    
    def _exchange_code_for_token(self, code):
        """Exchange Discord OAuth code for access token."""
        try:
            data = {
                "client_id": settings.DISCORD_CLIENT_ID,
                "client_secret": settings.DISCORD_CLIENT_SECRET,
                "grant_type": "authorization_code",
                "code": code,
                "redirect_uri": settings.DISCORD_OAUTH_REDIRECT_URI,
            }
            
            response = requests.post(
                self.DISCORD_TOKEN_URL,
                data=data,
                headers={"Content-Type": "application/x-www-form-urlencoded"}
            )
            
            if response.status_code == 200:
                return response.json()
            
            logger.error(f"Discord token exchange failed: {response.text}")
            return None
            
        except Exception as e:
            logger.error(f"Discord token exchange error: {e}")
            return None
    
    def _get_discord_user(self, access_token):
        """Get Discord user info using access token."""
        try:
            response = requests.get(
                f"{self.DISCORD_API_URL}/users/@me",
                headers={"Authorization": f"Bearer {access_token}"}
            )
            
            if response.status_code == 200:
                return response.json()
            
            logger.error(f"Discord user fetch failed: {response.text}")
            return None
            
        except Exception as e:
            logger.error(f"Discord user fetch error: {e}")
            return None

    def _get_success_html(self, discord_username, tiktok_username):
        """Generate success HTML for linked accounts."""
        return f"""
        <!DOCTYPE html>
        <html lang="en">
        <head>
            <meta charset="UTF-8">
            <meta name="viewport" content="width=device-width, initial-scale=1.0">
            <title>Account Linked Successfully!</title>
            <style>
                body {{
                    font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, sans-serif;
                    display: flex;
                    justify-content: center;
                    align-items: center;
                    min-height: 100vh;
                    margin: 0;
                    background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
                }}
                .container {{
                    background: white;
                    padding: 40px;
                    border-radius: 16px;
                    box-shadow: 0 10px 40px rgba(0,0,0,0.2);
                    text-align: center;
                    max-width: 450px;
                }}
                h1 {{
                    color: #10b981;
                    margin-bottom: 10px;
                }}
                .success-icon {{
                    font-size: 64px;
                    margin-bottom: 20px;
                }}
                .account-info {{
                    background: #f0fdf4;
                    border: 1px solid #86efac;
                    border-radius: 8px;
                    padding: 20px;
                    margin: 20px 0;
                }}
                .account-row {{
                    display: flex;
                    align-items: center;
                    justify-content: center;
                    margin: 10px 0;
                }}
                .discord-badge {{
                    background: #5865F2;
                    color: white;
                    padding: 5px 12px;
                    border-radius: 20px;
                    font-weight: 500;
                }}
                .tiktok-badge {{
                    background: #000;
                    color: white;
                    padding: 5px 12px;
                    border-radius: 20px;
                    font-weight: 500;
                }}
                .link-icon {{
                    margin: 0 15px;
                    color: #10b981;
                    font-size: 24px;
                }}
                .message {{
                    color: #6b7280;
                    margin-top: 20px;
                }}
            </style>
        </head>
        <body>
            <div class="container">
                <div class="success-icon">🎉</div>
                <h1>Account Linked!</h1>
                <div class="account-info">
                    <div class="account-row">
                        <span class="discord-badge">Discord: {discord_username}</span>
                        <span class="link-icon">🔗</span>
                        <span class="tiktok-badge">TikTok: @{tiktok_username}</span>
                    </div>
                </div>
                <p class="message">
                    Your accounts are now connected!<br>
                    You can close this window and return to Discord.
                </p>
            </div>
        </body>
        </html>
        """

