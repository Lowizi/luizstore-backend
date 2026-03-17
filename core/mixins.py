"""
Reusable model mixins for LuizStores.
"""

import uuid
from django.db import models


class UUIDMixin(models.Model):
    """
    Mixin that replaces the default auto-increment ID with UUID4.
    
    Usage:
        class MyModel(UUIDMixin, models.Model):
            name = models.CharField(max_length=100)
    """
    
    id = models.UUIDField(
        primary_key=True,
        default=uuid.uuid4,
        editable=False,
        help_text='Unique identifier for this record'
    )
    
    class Meta:
        abstract = True


class TimestampMixin(models.Model):
    """
    Mixin that adds created_at and updated_at timestamps.
    
    Usage:
        class MyModel(TimestampMixin, models.Model):
            name = models.CharField(max_length=100)
    """
    
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        abstract = True


class BaseModelMixin(UUIDMixin, TimestampMixin):
    """
    Combined mixin with UUID primary key and timestamps.
    
    Usage:
        class MyModel(BaseModelMixin):
            name = models.CharField(max_length=100)
    """
    
    class Meta:
        abstract = True
