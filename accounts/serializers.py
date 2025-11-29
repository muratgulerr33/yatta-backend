from rest_framework import serializers
from django.contrib.auth import get_user_model
from django.contrib.auth.models import Group
from .models import Role, UserRole
from main_app.models import MemberProfile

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
    phone = serializers.CharField(required=False, allow_blank=True, max_length=32, write_only=False)
    city = serializers.CharField(required=False, allow_blank=True, max_length=100, write_only=False)
    district = serializers.CharField(required=False, allow_blank=True, max_length=100, write_only=False)

    class Meta:
        model = User
        fields = ['id', 'username', 'email', 'first_name', 'last_name', 'role', 'groups', 'is_active', 'phone', 'city', 'district']
        read_only_fields = ['id', 'username', 'email', 'role', 'groups', 'is_active']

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

    def to_representation(self, instance):
        """Read işlemlerinde phone, city, district değerlerini MemberProfile'dan al"""
        representation = super().to_representation(instance)
        try:
            if hasattr(instance, 'member_profile') and instance.member_profile:
                representation['phone'] = instance.member_profile.phone or ''
                representation['city'] = instance.member_profile.city or ''
                representation['district'] = instance.member_profile.district or ''
            else:
                representation['phone'] = ''
                representation['city'] = ''
                representation['district'] = ''
        except:
            representation['phone'] = ''
            representation['city'] = ''
            representation['district'] = ''
        return representation

    def update(self, instance, validated_data):
        """Update işlemlerinde first_name, last_name ve MemberProfile'ı güncelle"""
        # User modelindeki alanları güncelle
        first_name = validated_data.pop('first_name', None)
        last_name = validated_data.pop('last_name', None)
        phone = validated_data.pop('phone', None)
        city = validated_data.pop('city', None)
        district = validated_data.pop('district', None)

        if first_name is not None:
            instance.first_name = first_name
        if last_name is not None:
            instance.last_name = last_name
        instance.save()

        # MemberProfile'ı güncelle veya oluştur
        member_profile, created = MemberProfile.objects.get_or_create(user=instance)
        if phone is not None:
            member_profile.phone = phone
        if city is not None:
            member_profile.city = city
        if district is not None:
            member_profile.district = district
        member_profile.save()

        return instance

