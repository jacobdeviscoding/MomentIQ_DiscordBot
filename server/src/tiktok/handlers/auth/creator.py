from django.http import HttpResponse, HttpResponseRedirect
from django.conf import settings
from rest_framework.exceptions import ValidationError
from core.responses import ResponseMixin
from integration.tiktok import TikTokCreatorAPI
from rest_framework import status
from tiktok.services.tiktok_creator import CreatorAuthService, SellerAuthService, PartnerAuthService
from tiktok.services.user import UserService
from core.logger import logger
from core.responses import Response
from tiktok.commons import prepare_creator_auth_link, get_success_html, get_failure_html, get_success_html_with_code


class TiktokAuthHandler(ResponseMixin):
    def __init__(self) -> None:
        self.creator_api = TikTokCreatorAPI()
        self.seller_auth_service = SellerAuthService()
        self.partner_auth_service = PartnerAuthService()

    def tiktok_auth_start(self, request):
        """
        Generate a unique code and redirect to TikTok authorization.
        This is the universal entry point for auth from any platform.
        """
        from tiktok.models import AuthSession

        platform = request.query_params.get("platform", "other")

        # Create auth session with unique code
        session = AuthSession.create_session(platform=platform)
        logger.info(f"🔐 Created auth session: code={session.code}, platform={platform}")

        # Build TikTok auth URL with the code as state
        auth_url = f"{settings.CREATOR_AUTH_WITH_APP_URL}?app_key={settings.APP_KEY}&state={session.code}"

        return HttpResponseRedirect(auth_url)

    def tiktok_auth_callback(self, request):
        code = request.query_params.get("code")
        state = request.query_params.get("state")
        if not state and code:
            # If state is not provided, we cannot proceed with the Seller authentication
            response = self.creator_api.exchange_code_for_token(code)
            self.seller_auth_service.update_or_create_seller_auth_info(response)
            html_content = get_success_html()
            return HttpResponse(html_content, content_type="text/html")
        if not code or not state:
            return Response(
                success=False,
                status_code=status.HTTP_400_BAD_REQUEST,
                errors="Code or State Not provided.",
            )

        # Check if state is a 5-digit auth code or a discord ID
        from tiktok.models import AuthSession

        # Debug: Log what we're looking for
        logger.info(f"🔍 Looking up auth session for state: {state}")

        auth_session = AuthSession.get_valid_session(state)

        # Debug: Check if session exists at all (even if invalid)
        try:
            any_session = AuthSession.objects.get(code=state.upper())
            logger.info(f"🔍 Found session: code={any_session.code}, used={any_session.used}, expired={any_session.is_expired}, valid={any_session.is_valid}")
        except AuthSession.DoesNotExist:
            logger.warning(f"⚠️ No auth session exists with code: {state}")

        if auth_session:
            # State is an auth code - handle code-based auth
            logger.info(f"✅ Using code-based auth flow for code: {state}")
            return self._handle_code_based_auth(code, auth_session)
        else:
            # State is a discord ID - handle legacy auth
            logger.info(f"ℹ️ Using legacy auth flow (state={state} is not a valid auth code)")
            return self._handle_discord_id_auth(code, state)

    def _handle_code_based_auth(self, code, auth_session):
        """Handle authorization using 5-digit code."""
        try:
            response = self.creator_api.exchange_code_for_token(code)

            # Create TTCreator without linking to User yet
            creator = CreatorAuthService().create_auth_info_without_user(response)

            # Mark session as used and link to creator
            auth_session.mark_as_used(creator=creator)

            logger.info(f"✅ Code-based auth successful: code={auth_session.code}, creator={creator.username}")

            # Create Discord invite for auto-linking
            discord_invite_url = self._create_discord_invite(auth_session)

            # Show success page with Discord invite button
            html_content = get_success_html_with_code(
                auth_session.code,
                creator.username,
                discord_invite_url=discord_invite_url
            )
            return HttpResponse(html_content, content_type="text/html")

        except ValidationError as err:
            logger.error(f"Validation error in code-based auth: {err}")
            error_msg = "This TikTok account is already linked to another user"
            html_content = get_failure_html(error_msg)
            return HttpResponse(html_content, content_type="text/html")
        except Exception as err:
            logger.error(f"Exception in code-based auth: {err}")
            error_msg = "An error occurred during authorization"
            html_content = get_failure_html(error_msg)
            return HttpResponse(html_content, content_type="text/html")

    def _create_discord_invite(self, auth_session):
        """Create a unique Discord invite for auto-linking."""
        import requests

        try:
            # Call the Discord bot API to create an invite
            discord_bot_url = f"{settings.DISCORD_BOT_API_URL}/api/create-discord-invite"
            response = requests.post(
                discord_bot_url,
                json={'auth_code': auth_session.code},
                timeout=10
            )

            if response.status_code == 200:
                data = response.json()
                if data.get('success'):
                    invite_code = data.get('invite_code')
                    invite_url = data.get('invite_url')

                    # Save invite code to auth session
                    auth_session.discord_invite_code = invite_code
                    auth_session.save()

                    logger.info(f"✅ Created Discord invite: {invite_code} for auth code: {auth_session.code}")
                    return invite_url

            logger.warning(f"Failed to create Discord invite: {response.text}")
            return None

        except Exception as e:
            logger.error(f"Error creating Discord invite: {e}")
            return None

    def _handle_discord_id_auth(self, code, discord_id):
        """Handle legacy authorization using Discord ID as state."""
        try:
            user = UserService().get_create_user(discord_id)
            response = self.creator_api.exchange_code_for_token(code)
            CreatorAuthService().update_or_create_auth_info(response, user, discord_id)
            html_content = get_success_html()
        except ValidationError as err:
            print("Validation error: {}".format(err))
            error_msg = "This shop is already associated with another user"
            html_content = get_failure_html(error_msg)
        except Exception as err:
            print("Exception: {}".format(err))
            error_msg = "An error occurred"
            html_content = get_failure_html(error_msg)
        return HttpResponse(html_content, content_type="text/html")

    def tiktok_auth_verify(self, request):
        discord_id = request.query_params.get("discord_id")

        from tiktok.models import TTCreator
        from core.models import User

        # Check if User exists
        user = User.objects.filter(discord_id=discord_id).first()

        # Check if TTCreator exists (this is the actual TikTok authorization)
        creator = None
        if user:
            creator = TTCreator.objects.filter(discord_id=user).first()

        # If no TTCreator record, user needs to authenticate
        if not creator:
            return self.success_response(
                data=prepare_creator_auth_link(discord_id),
                message="Please Auth the creator with TikTok App first.",
            )

        # User is authenticated - return info with option to unauthorize
        return self.success_response(
            data={
                "authenticated": True,
                "tiktok_username": creator.username if creator else None,
                "unauthorize_url": f"https://api.bemomentiq.com/v1/tiktok/auth/unauthorize/?discord_id={discord_id}",
            },
            message="User is already authenticated."
        )

    def tiktok_unauthorize(self, request):
        """
        Unauthorize a creator by deleting their TTCreator record.
        This allows them to re-authorize with a different TikTok account.

        Args:
            request: HTTP request containing discord_id parameter

        Returns:
            Response with auth link for re-authorization
        """
        from tiktok.models import TTCreator
        from core.models import User

        discord_id = request.query_params.get("discord_id")
        if not discord_id:
            return Response(
                success=False,
                status_code=status.HTTP_400_BAD_REQUEST,
                errors="discord_id is required.",
            )

        try:
            # Find and delete the TTCreator record
            user = User.objects.filter(discord_id=discord_id).first()
            if not user:
                return self.success_response(
                    data=prepare_creator_auth_link(discord_id),
                    message="User not found. Use this link to authorize.",
                )

            # Delete TTCreator if exists
            creator = TTCreator.objects.filter(discord_id=user).first()
            if creator:
                username = creator.username
                logger.info(f"🔓 Unauthorizing creator {username} (discord_id: {discord_id})")
                creator.delete()

                return self.success_response(
                    data=prepare_creator_auth_link(discord_id),
                    message=f"Use this link to un-authorize.",
                )
            else:
                return self.success_response(
                    data=prepare_creator_auth_link(discord_id),
                    message="No TikTok authorization found. Use this link to authorize.",
                )

        except Exception as e:
            logger.error(f"❌ Error unauthorizing user {discord_id}: {e}")
            return Response(
                success=False,
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                errors=f"Error unauthorizing: {str(e)}",
            )

    def tiktok_link_code(self, request):
        """
        Link a Discord account to a TikTok authorization using a 5-digit code.

        Args:
            request: HTTP request containing code and discord_id parameters

        Returns:
            Response with success/failure message
        """
        from tiktok.models import AuthSession, TTCreator
        from core.models import User
        from tiktok.services.discord_username import DiscordUsernameService

        code = request.data.get("code") or request.query_params.get("code")
        discord_id = request.data.get("discord_id") or request.query_params.get("discord_id")

        if not code:
            return Response(
                success=False,
                status_code=status.HTTP_400_BAD_REQUEST,
                errors="Code is required.",
            )

        if not discord_id:
            return Response(
                success=False,
                status_code=status.HTTP_400_BAD_REQUEST,
                errors="Discord ID is required.",
            )

        # Look up the auth session
        auth_session = AuthSession.get_valid_session(code)

        if not auth_session:
            # Check if code exists but is expired/used
            try:
                session = AuthSession.objects.get(code=code.upper())
                if session.used:
                    return Response(
                        success=False,
                        status_code=status.HTTP_400_BAD_REQUEST,
                        errors="This code has already been used.",
                    )
                elif session.is_expired:
                    return Response(
                        success=False,
                        status_code=status.HTTP_400_BAD_REQUEST,
                        errors="This code has expired. Please authorize again.",
                    )
            except AuthSession.DoesNotExist:
                pass

            return Response(
                success=False,
                status_code=status.HTTP_404_NOT_FOUND,
                errors="Invalid code. Please check and try again.",
            )

        # Check if there's a creator linked to this session
        if not auth_session.creator:
            return Response(
                success=False,
                status_code=status.HTTP_400_BAD_REQUEST,
                errors="No TikTok account linked to this code. Please complete TikTok authorization first.",
            )

        creator = auth_session.creator

        # Check if this discord_id is already linked to another creator
        user, _ = User.objects.get_or_create(
            discord_id=discord_id,
            defaults={"is_active": True}
        )

        existing_creator = TTCreator.objects.filter(discord_id=user).first()
        if existing_creator and existing_creator.id != creator.id:
            return Response(
                success=False,
                status_code=status.HTTP_400_BAD_REQUEST,
                errors=f"Your Discord is already linked to TikTok account @{existing_creator.username}. Unauthorize first to link a new account.",
            )

        # Get Discord username
        discord_service = DiscordUsernameService()
        discord_username = discord_service.get_discord_username(discord_id)

        # Update the creator to link to the real user
        old_temp_user = creator.discord_id
        creator.discord_id = user
        creator.discord_username = discord_username
        creator.save()

        # Clean up temporary user if it was a pending user
        if old_temp_user and old_temp_user.discord_id.startswith("pending_"):
            old_temp_user.delete()

        # Mark the session as used
        auth_session.mark_as_used(creator=creator)

        logger.info(f"✅ Linked Discord {discord_id} ({discord_username}) to TikTok @{creator.username}")

        return self.success_response(
            data={
                "tiktok_username": creator.username,
                "discord_username": discord_username,
            },
            message=f"Successfully linked TikTok account @{creator.username} to your Discord!"
        )

    def tiktok_partner_auth_callback(self, request):
        """
        Handle TikTok Partner authorization callback.

        Args:
            request: HTTP request containing code and state parameters

        Returns:
            HttpResponse with success or failure HTML
        """
        code = request.query_params.get("code")
        state = request.query_params.get("state")  # This should be the discord_id

        if not code:
            error_msg = "Authorization code not provided"
            html_content = get_failure_html(error_msg)
            return HttpResponse(html_content, content_type="text/html")

        try:
            logger.info(f"🔧 DEBUG: Partner callback - code: {code[:20]}..., state: {state}")

            # Exchange code for token
            response = self.creator_api.exchange_code_for_token(code)
            logger.info(f"🔧 DEBUG: Token exchange response keys: {list(response.keys()) if response else 'None'}")

            # Save partner auth info with discord_id from state
            self.partner_auth_service.update_or_create_partner_auth_info(response, state)

            logger.info(f"✅ Successfully authorized partner for discord_id: {state}")
            html_content = get_success_html()

        except ValidationError as err:
            logger.error(f"Validation error in partner auth: {err}")
            error_msg = "Partner authorization validation failed"
            html_content = get_failure_html(error_msg)

        except Exception as err:
            logger.error(f"Exception in partner auth: {err}")
            error_msg = "An error occurred during partner authorization"
            html_content = get_failure_html(error_msg)

        return HttpResponse(html_content, content_type="text/html")

    def create_discord_invite(self, request):
        """
        API endpoint to create a unique Discord invite for auto-linking.
        This is exposed via Swagger for easy testing.
        """
        import requests

        auth_code = request.query_params.get("auth_code")

        if not auth_code:
            return Response(
                success=False,
                status_code=status.HTTP_400_BAD_REQUEST,
                errors="auth_code is required",
            )

        try:
            # Call the Discord bot API to create an invite
            discord_bot_url = f"{settings.DISCORD_BOT_API_URL}/api/create-discord-invite"
            response = requests.post(
                discord_bot_url,
                json={'auth_code': auth_code},
                timeout=10
            )

            if response.status_code == 200:
                data = response.json()
                if data.get('success'):
                    # Optionally save invite code to auth session
                    from tiktok.models import AuthSession
                    auth_session = AuthSession.objects.filter(code=auth_code.upper()).first()
                    if auth_session:
                        auth_session.discord_invite_code = data.get('invite_code')
                        auth_session.save()

                    return self.success_response(
                        data={
                            "invite_code": data.get('invite_code'),
                            "invite_url": data.get('invite_url'),
                            "expires_at": data.get('expires_at'),
                        },
                        message="Discord invite created successfully"
                    )

            # If we get here, the Discord bot returned an error
            error_data = response.json() if response.headers.get('content-type', '').startswith('application/json') else {}
            error_msg = error_data.get('error', f'Discord bot returned status {response.status_code}')

            return Response(
                success=False,
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                errors=f"Failed to create Discord invite: {error_msg}",
            )

        except requests.exceptions.ConnectionError:
            return Response(
                success=False,
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                errors="Cannot connect to Discord bot service",
            )
        except Exception as e:
            logger.error(f"Error creating Discord invite: {e}")
            return Response(
                success=False,
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                errors=f"Error creating Discord invite: {str(e)}",
            )
