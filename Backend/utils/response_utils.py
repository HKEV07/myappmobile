from rest_framework.response import Response

def success_response(data, status=200):
    return Response({"success": True, **data}, status=status)

def error_response(message, status=400):
    return Response({"success": False, "error": message}, status=status)
