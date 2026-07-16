from adrf import serializers


class AuthTokenParamSerializer(serializers.Serializer):
    auth_token = serializers.CharField(
        error_messages={"required": "Query parameter is required"})
