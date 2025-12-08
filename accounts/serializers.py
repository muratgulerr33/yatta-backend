from rest_framework import serializers
from django.contrib.auth import get_user_model
from django.contrib.auth.models import Group
from .models import Role, UserRole
from main_app.models import MemberProfile

User = get_user_model()


class RegisterSerializer(serializers.Serializer):
    username = serializers.CharField(required=False)  # Otomatik doldurulacak
    email = serializers.EmailField(required=True)
    password = serializers.CharField(
        write_only=True,
        required=True,
        min_length=8,
        style={'input_type': 'password'}
    )

    def validate(self, attrs):
        # Email veya username'den birini al (email öncelikli)
        email = attrs.get('email') or attrs.get('username')
        
        if not email:
            raise serializers.ValidationError({"email": "E-posta adresi gereklidir."})
        
        # Email'i normalize et
        email = email.lower().strip()
        
        # Email format kontrolü (EmailField zaten yapıyor ama tekrar kontrol edelim)
        if User.objects.filter(email=email).exists():
            raise serializers.ValidationError({"email": "Bu e-posta adresi zaten kullanılıyor."})
        
        # Username kontrolü (username = email olduğu için)
        if User.objects.filter(username=email).exists():
            raise serializers.ValidationError({"email": "Bu e-posta adresi zaten kullanılıyor."})
        
        # Username ve email senkronizasyonu
        attrs['email'] = email
        attrs['username'] = email
        
        return attrs

    def create(self, validated_data):
        email = validated_data['email']
        password = validated_data['password']

        # Kullanıcı oluştur (username = email)
        user = User.objects.create_user(
            username=email,
            email=email,
            password=password
        )

        # Varsayılan member rolünü ata
        member_role, _ = Role.objects.get_or_create(
            slug='member',
            defaults={'name': 'Member'}
        )
        UserRole.objects.update_or_create(
            user=user,
            defaults={'role': member_role}
        )

        # MemberProfile otomatik oluştur
        MemberProfile.objects.get_or_create(user=user)

        return user


class LoginSerializer(serializers.Serializer):
    username = serializers.CharField(required=False)  # Geriye dönük uyumluluk için
    email = serializers.EmailField(required=False)
    password = serializers.CharField(
        write_only=True,
        required=True,
        style={'input_type': 'password'}
    )

    def validate(self, attrs):
        from django.contrib.auth import authenticate
        
        identifier = (attrs.get('email') or attrs.get('username') or '').strip()
        password = attrs.get('password')
        
        if not identifier:
            raise serializers.ValidationError(
                {"non_field_errors": ["E-posta ve şifre zorunludur."]}
            )
        
        if not password:
            raise serializers.ValidationError(
                {"non_field_errors": ["Şifre gereklidir."]}
            )
        
        # E-posta mı, username mi?
        if "@" in identifier:
            # E-posta → case-insensitive ara
            email = identifier.lower()
            user_obj = User.objects.filter(email__iexact=email).first()
            
            if user_obj is None:
                raise serializers.ValidationError(
                    {"non_field_errors": ["Geçersiz e-posta adresi veya şifre."]}
                )
            
            # Bulunan user'ın gerçek username'i ile authenticate et
            user = authenticate(
                request=self.context.get('request'),
                username=user_obj.username,
                password=password
            )
        else:
            # Username → case-insensitive ara
            username = identifier.lower()
            user_obj = User.objects.filter(username__iexact=username).first()
            
            if user_obj is None:
                raise serializers.ValidationError(
                    {"non_field_errors": ["Geçersiz e-posta adresi veya şifre."]}
                )
            
            # Bulunan user'ın gerçek username'i ile authenticate et
            user = authenticate(
                request=self.context.get('request'),
                username=user_obj.username,
                password=password
            )
        
        if user is None:
            raise serializers.ValidationError(
                {"non_field_errors": ["Geçersiz e-posta adresi veya şifre."]}
            )
        
        if not user.is_active:
            raise serializers.ValidationError(
                {"non_field_errors": ["Hesabınız aktif değil."]}
            )
        
        attrs['user'] = user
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

