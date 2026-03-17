"""
Custom exception handler for standardized API error responses.

All errors return:
{
    "status": 400,
    "message": "Error description",
    "errors": {...}  // optional, for validation errors
}
"""

from rest_framework.views import exception_handler
from rest_framework import status


def custom_exception_handler(exc, context):
    """
    Custom exception handler that returns standardized error responses.
    """
    response = exception_handler(exc, context)
    
    if response is not None:
        status_code = response.status_code
        
        # Extract error message
        if isinstance(response.data, dict):
            # Handle DRF validation errors
            if 'detail' in response.data:
                message = str(response.data['detail'])
                errors = None
            else:
                # Multiple field errors
                message = 'Validation failed'
                errors = response.data
        elif isinstance(response.data, list):
            message = str(response.data[0]) if response.data else 'An error occurred'
            errors = None
        else:
            message = str(response.data)
            errors = None
        
        # Build standardized response
        custom_response = {
            'status': status_code,
            'message': message,
        }
        
        if errors:
            custom_response['errors'] = errors
        
        response.data = custom_response
    
    return response
