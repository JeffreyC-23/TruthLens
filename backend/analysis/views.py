# analysis/views.py — API view that handles the /api/analyze/ endpoint.
# A DRF APIView maps HTTP methods (GET, POST, etc.) to Python methods.
# This view only implements POST — it receives article text and returns analysis.

from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework import status

from .serializers import AnalyzeRequestSerializer
from .services.orchestrator import run_analysis


class AnalyzeView(APIView):
    def post(self, request):
        # Step 1: Validate the incoming request body using our serializer.
        # request.data is the parsed JSON body from the frontend.
        serializer = AnalyzeRequestSerializer(data=request.data)

        # If validation fails (e.g., text too short, missing field),
        # return a 400 Bad Request with the specific error messages.
        if not serializer.is_valid():
            return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

        # Step 2: Extract the cleaned, validated text from the serializer.
        # We use validated_data (not request.data) to ensure it's been sanitized.
        text = serializer.validated_data['text']

        # Step 3: Pass the text to the orchestrator, which decides which AI agent(s) to run.
        # In MVP this calls gpt_agent directly. In multi-agent mode, it fans out to all agents.
        try:
            result = run_analysis(text)
            return Response(result, status=status.HTTP_200_OK)
        except Exception as e:
            # Catch any unexpected errors (e.g., OpenAI API down, bad API key)
            # and return a 500 with the error message for debugging.
            return Response(
                {'error': str(e)},
                status=status.HTTP_500_INTERNAL_SERVER_ERROR,
            )
