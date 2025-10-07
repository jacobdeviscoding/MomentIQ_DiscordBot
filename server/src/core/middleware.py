from django.http import HttpResponse
from django.utils.deprecation import MiddlewareMixin
import logging

logger = logging.getLogger(__name__)


class BotBlockerMiddleware(MiddlewareMixin):
    """
    Middleware to block common bot/scanner requests and reduce log noise.
    """
    
    # Common bot/scanner paths to block
    BLOCKED_PATHS = [
        '/.env',
        '/.git/',
        '/phpinfo',
        '/php.php',
        '/test.php',
        '/info.php',
        '/cgi-bin/',
        '/owa/',
        '/webui/',
        '/geoserver/',
        '/ReportServer',
        '/_profiler/',
        '/admin/config.php',
        '/developmentserver/',
        '/aaa9',
        '/aab9',
    ]
    
    # Paths to silently ignore (return 404 without logging)
    SILENT_PATHS = [
        '/favicon.ico',
        '/robots.txt',
        '/sitemap.xml',
        '/.well-known/',
    ]
    
    def process_request(self, request):
        path = request.path_info
        
        # Block malicious bot requests with 403
        if any(blocked in path for blocked in self.BLOCKED_PATHS):
            logger.warning(f"Blocked bot request: {request.method} {path} from {self.get_client_ip(request)}")
            return HttpResponse("Forbidden", status=403)
        
        # Silently handle common browser requests
        if any(silent in path for silent in self.SILENT_PATHS):
            return HttpResponse("Not Found", status=404)
        
        return None
    
    def get_client_ip(self, request):
        """Get the real client IP address."""
        x_forwarded_for = request.META.get('HTTP_X_FORWARDED_FOR')
        if x_forwarded_for:
            ip = x_forwarded_for.split(',')[0]
        else:
            ip = request.META.get('REMOTE_ADDR')
        return ip
