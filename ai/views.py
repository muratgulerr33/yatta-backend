import os
from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework import status

# OpenAI import - opsiyonel (paket yüklü değilse None)
try:
    from openai import OpenAI
    OPENAI_AVAILABLE = True
except ImportError:
    OpenAI = None
    OPENAI_AVAILABLE = False

# OpenAI client - lazy initialization (API key yoksa None döner)
def get_openai_client():
    """OpenAI client'ı lazy olarak döndürür"""
    if not OPENAI_AVAILABLE:
        return None
    api_key = os.getenv('OPENAI_API_KEY')
    if not api_key:
        return None
    return OpenAI(api_key=api_key)


class RelayAPIView(APIView):
    """
    /api/ai/relay/ endpoint'i:
    - Gelen prompt'u alır
    - OpenAI API'ye gönderir
    - Yanıtı JSON olarak döndürür
    """

    def post(self, request):
        prompt = request.data.get("prompt")
        model = request.data.get("model", "gpt-4o")

        if not prompt:
            return Response({"error": "Prompt gerekli."}, status=status.HTTP_400_BAD_REQUEST)

        try:
            if not OPENAI_AVAILABLE:
                return Response({"error": "OpenAI paketi yüklü değil. 'pip install openai' komutu ile yükleyebilirsiniz."}, status=status.HTTP_503_SERVICE_UNAVAILABLE)
            
            client = get_openai_client()
            if not client:
                return Response({"error": "OPENAI_API_KEY ayarlanmamış."}, status=status.HTTP_500_INTERNAL_SERVER_ERROR)
            
            resp = client.chat.completions.create(
                model=model,
                messages=[
                    {"role": "system", "content": "You are Yatta Assistant integrated with Django."},
                    {"role": "user", "content": prompt},
                ],
                temperature=0.7,
            )

            return Response({
                "model": model,
                "reply": resp.choices[0].message.content,
            })
        except Exception as e:
            return Response({"error": str(e)}, status=status.HTTP_500_INTERNAL_SERVER_ERROR)

from django.shortcuts import render

# Create your views here.
