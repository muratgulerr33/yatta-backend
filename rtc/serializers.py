from rest_framework import serializers


class LivekitTokenRequestSerializer(serializers.Serializer):
    """LiveKit token endpoint için request serializer"""
    conversation_id = serializers.IntegerField(required=True)
    call_type = serializers.ChoiceField(
        choices=['audio', 'video'],
        required=True
    )
    call_id = serializers.CharField(required=False, allow_blank=True, allow_null=True)


class LivekitTokenResponseSerializer(serializers.Serializer):
    """LiveKit token endpoint için response serializer"""
    livekit_url = serializers.CharField()
    room = serializers.CharField()
    token = serializers.CharField()
    identity = serializers.CharField()
    call_type = serializers.CharField()






