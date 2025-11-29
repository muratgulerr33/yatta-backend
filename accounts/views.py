from rest_framework import status
from rest_framework.decorators import api_view, permission_classes
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.response import Response
from django.contrib.auth import get_user_model
from rest_framework_simplejwt.tokens import RefreshToken
from django.conf import settings
from .serializers import RegisterSerializer, LoginSerializer, UserSerializer

User = get_user_model()


def set_jwt_cookie(response, user):
    """JWT token'ı HttpOnly cookie olarak set eder"""
    refresh = RefreshToken.for_user(user)
    
    # Access token'ı cookie'ye ekle
    response.set_cookie(
        'access_token',
        str(refresh.access_token),
        httponly=True,
        secure=not settings.DEBUG,  # Production'da HTTPS zorunlu
        samesite='Lax',
        max_age=60 * 60 * 24,  # 24 saat
        path='/'
    )
    
    # Refresh token'ı cookie'ye ekle
    response.set_cookie(
        'refresh_token',
        str(refresh),
        httponly=True,
        secure=not settings.DEBUG,
        samesite='Lax',
        max_age=60 * 60 * 24 * 7,  # 7 gün
        path='/'
    )
    
    return response


@api_view(['POST'])
@permission_classes([AllowAny])
def register_view(request):
    """Kullanıcı kayıt endpoint'i"""
    serializer = RegisterSerializer(data=request.data)
    
    if serializer.is_valid():
        user = serializer.save()
        
        # JWT token oluştur ve cookie'ye ekle
        response = Response({
            'success': True,
            'message': 'Kayıt başarılı',
            'user': UserSerializer(user).data
        }, status=status.HTTP_201_CREATED)
        
        response = set_jwt_cookie(response, user)
        return response
    
    return Response({
        'success': False,
        'errors': serializer.errors
    }, status=status.HTTP_400_BAD_REQUEST)


@api_view(['POST'])
@permission_classes([AllowAny])
def login_view(request):
    """Kullanıcı giriş endpoint'i"""
    serializer = LoginSerializer(data=request.data)
    
    if serializer.is_valid():
        user = serializer.validated_data['user']
        
        # JWT token oluştur ve cookie'ye ekle
        response = Response({
            'success': True,
            'message': 'Giriş başarılı',
            'user': UserSerializer(user).data
        }, status=status.HTTP_200_OK)
        
        response = set_jwt_cookie(response, user)
        return response
    
    return Response({
        'success': False,
        'errors': serializer.errors
    }, status=status.HTTP_400_BAD_REQUEST)


@api_view(['GET', 'PATCH'])
@permission_classes([IsAuthenticated])
def me_view(request):
    """Mevcut kullanıcı bilgilerini döndürür veya günceller"""
    if request.method == 'GET':
        return Response({
            'success': True,
            'user': UserSerializer(request.user).data
        }, status=status.HTTP_200_OK)
    
    elif request.method == 'PATCH':
        serializer = UserSerializer(request.user, data=request.data, partial=True)
        if serializer.is_valid():
            serializer.save()
            return Response({
                'success': True,
                'message': 'Profil bilgileri güncellendi',
                'user': UserSerializer(request.user).data
            }, status=status.HTTP_200_OK)
        return Response({
            'success': False,
            'errors': serializer.errors
        }, status=status.HTTP_400_BAD_REQUEST)


@api_view(['POST'])
@permission_classes([IsAuthenticated])
def logout_view(request):
    """Kullanıcı çıkış endpoint'i"""
    response = Response({
        'success': True,
        'message': 'Çıkış başarılı'
    }, status=status.HTTP_200_OK)
    
    # Cookie'leri sil
    response.delete_cookie('access_token')
    response.delete_cookie('refresh_token')
    
    return response

