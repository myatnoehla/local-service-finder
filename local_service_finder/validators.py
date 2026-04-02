from django.core.exceptions import ValidationError


def validate_file_size(file, max_size_mb):
    # Convert MB to Bytes
    max_size = max_size_mb * 1024 * 1024  
    if file.size > max_size:
        raise ValidationError("File size must be less than {max_size_mb}MB!").format(max_size_mb=max_size_mb)
