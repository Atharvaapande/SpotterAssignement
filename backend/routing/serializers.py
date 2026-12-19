from rest_framework import serializers


class LocationInputSerializer(serializers.Serializer):
    label = serializers.CharField(required=False, allow_blank=True, default="")
    lat = serializers.FloatField(min_value=-90.0, max_value=90.0)
    lon = serializers.FloatField(min_value=-180.0, max_value=180.0)


class RouteAnalyzeRequestSerializer(serializers.Serializer):
    origin = serializers.JSONField()
    destination = serializers.JSONField()
    departure_time = serializers.DateTimeField()
    load_weight_lb = serializers.FloatField(min_value=0.0, max_value=200000.0)
    checkpoint_interval_miles = serializers.ChoiceField(choices=[10, 25, 50], default=25)
