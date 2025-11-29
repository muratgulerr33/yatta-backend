from django.http import JsonResponse
import time

def ping(request):
    """Basit health check endpoint - hızlı response"""
    return JsonResponse({
        "ok": True,
        "service": "api",
        "status": "healthy",
        "timestamp": time.time()
    })
