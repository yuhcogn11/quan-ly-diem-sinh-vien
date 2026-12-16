from rest_framework.permissions import AllowAny
from rest_framework.response import Response
from rest_framework.views import APIView


class PingView(APIView):
    """Kiem tra server con song: GET /api/ping/"""

    permission_classes = [AllowAny]

    def get(self, request):
        return Response({"status": "ok"})
