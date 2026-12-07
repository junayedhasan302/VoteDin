"""Shared upload validation helpers for images and verification documents."""

import os
from django.conf import settings
from django.core.exceptions import ValidationError
from PIL import Image


def validate_image_upload(file_obj):
    """Validate uploaded image extension, size, and integrity."""
    if not file_obj:
        return
    ext = os.path.splitext(file_obj.name)[1].lower()
    allowed = getattr(settings, 'ALLOWED_IMAGE_EXTENSIONS', {'.jpg', '.jpeg', '.png', '.webp'})
    if ext not in allowed:
        raise ValidationError(f'Unsupported image type "{ext}". Allowed: {", ".join(sorted(allowed))}.')
    max_size = getattr(settings, 'FILE_UPLOAD_MAX_MEMORY_SIZE', 5 * 1024 * 1024)
    if getattr(file_obj, 'size', 0) > max_size:
        raise ValidationError('Image file size must not exceed 5 MB.')
    try:
        file_obj.seek(0)
        img = Image.open(file_obj)
        img.verify()
        file_obj.seek(0)
    except Exception:
        raise ValidationError('Uploaded file is not a valid image.')


def validate_document_upload(file_obj):
    """Validate uploaded verification document extension, size, and image integrity."""
    if not file_obj:
        return
    ext = os.path.splitext(file_obj.name)[1].lower()
    allowed = getattr(settings, 'ALLOWED_DOCUMENT_EXTENSIONS', {'.jpg', '.jpeg', '.png', '.pdf'})
    if ext not in allowed:
        raise ValidationError(f'Unsupported document type "{ext}". Allowed: {", ".join(sorted(allowed))}.')
    max_size = getattr(settings, 'FILE_UPLOAD_MAX_MEMORY_SIZE', 5 * 1024 * 1024)
    if getattr(file_obj, 'size', 0) > max_size:
        raise ValidationError('Document file size must not exceed 5 MB.')
    if ext in {'.jpg', '.jpeg', '.png'}:
        validate_image_upload(file_obj)
