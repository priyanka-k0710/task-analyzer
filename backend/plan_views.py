"""Stateless JSON planning endpoint."""
from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework import status
from planner import make_daily_plan


class DailyPlanView(APIView):
    def post(self, request):
        try:
            return Response(make_daily_plan(request.data))
        except ValueError as exc:
            return Response({"error": str(exc)}, status=status.HTTP_400_BAD_REQUEST)
