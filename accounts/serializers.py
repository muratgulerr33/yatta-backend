from rest_framework import serializers
from django.contrib.auth import get_user_model
from django.contrib.auth.models import Group
from .models import Role, UserRole

User = get_user_model()


class RegisterSerializer(serializers.Serializer):
    email = serializers.EmailField(required=True)
    password = serializers.CharField(
        write_only=True,
        required=True,
        min_length=8,
        style={'input_type': 'password'}
    )
    phone = serializers.CharField(required=False, allow_blank=True, max_length=20)
    city = serializers.CharField(required=False, allow_blank=True, max_length=100)
    district = serializers.CharField(required=False, allow_blank=True, max_length=100)

    def validate_email(self, value):
        if User.objects.filter(email=value).exists():
            raise serializers.ValidationError("Bu e-posta adresi zaten kullanılıyor.")
        return value

    def create(self, validated_data):
        email = validated_data['email']
        password = validated_data['password']
        phone = validated_data.get('phone', '')
        city = validated_data.get('city', '')
        district = validated_data.get('district', '')

        # Kullanıcı oluştur
        user = User.objects.create_user(
            username=email,  # Email'i username olarak kullan
            email=email,
            password=password
        )

        # Member rolünü ata
        try:
            member_role = Role.objects.get(slug='member')
            UserRole.objects.create(user=user, role=member_role)
        except Role.DoesNotExist:
            # Role yoksa oluştur (fallback)
            member_role = Role.objects.create(name='Üye', slug='member')
            UserRole.objects.create(user=user, role=member_role)

        # Seller grubuna ekle
        try:
            seller_group = Group.objects.get(name='seller')
            user.groups.add(seller_group)
        except Group.DoesNotExist:
            # Group yoksa oluştur (fallback)
            seller_group = Group.objects.create(name='seller')
            user.groups.add(seller_group)

        # Profil bilgilerini kaydet (MemberProfile varsa)
        # Şimdilik user modeline direkt kaydediyoruz
        # İleride MemberProfile modeli eklendiğinde oraya taşınabilir

        return user


class LoginSerializer(serializers.Serializer):
    email = serializers.EmailField(required=True)
    password = serializers.CharField(
        write_only=True,
        required=True,
        style={'input_type': 'password'}
    )

    def validate(self, attrs):
        email = attrs.get('email')
        password = attrs.get('password')

        if email and password:
            try:
                user = User.objects.get(email=email)
            except User.DoesNotExist:
                raise serializers.ValidationError("E-posta veya şifre hatalı.")

            if not user.check_password(password):
                raise serializers.ValidationError("E-posta veya şifre hatalı.")

            if not user.is_active:
                raise serializers.ValidationError("Hesabınız aktif değil.")

            attrs['user'] = user
        else:
            raise serializers.ValidationError("E-posta ve şifre gereklidir.")

        return attrs


class UserSerializer(serializers.ModelSerializer):
    role = serializers.SerializerMethodField()
    groups = serializers.SerializerMethodField()
    phone = serializers.SerializerMethodField()
    city = serializers.SerializerMethodField()
    district = serializers.SerializerMethodField()

    class Meta:
        model = User
        fields = ['id', 'username', 'email', 'first_name', 'last_name', 'role', 'groups', 'is_active', 'phone', 'city', 'district']
        read_only_fields = ['id', 'username', 'email', 'first_name', 'last_name', 'role', 'groups', 'is_active', 'phone', 'city', 'district']

    def get_role(self, obj):
        try:
            role_link = obj.role_link
            if role_link and role_link.role:
                return role_link.role.slug
        except UserRole.DoesNotExist:
            pass
        return None

    def get_groups(self, obj):
        return list(obj.groups.values_list('name', flat=True))

    def get_phone(self, obj):
        try:
            return obj.member_profile.phone if hasattr(obj, 'member_profile') and obj.member_profile else ''
        except:
            return ''

    def get_city(self, obj):
        try:
            return obj.member_profile.city if hasattr(obj, 'member_profile') and obj.member_profile else ''
        except:
            return ''

    def get_district(self, obj):
        try:
            return obj.member_profile.district if hasattr(obj, 'member_profile') and obj.member_profile else ''
        except:
            return ''

