"""
Custom User Model for LuizStores.

Key Design Decisions:
1. Email-based authentication (no username)
2. Single User table with role field (buyer/seller/admin)
3. AbstractBaseUser for full control over authentication
4. PermissionsMixin for Django's permission system

Why one User model with roles?
- One login system
- One JWT system
- Cleaner permissions
- Scales better than separate user models
"""

from django.contrib.auth.models import AbstractBaseUser, BaseUserManager, PermissionsMixin
from django.db import models

from core.mixins import UUIDMixin


class UserManager(BaseUserManager):
    """
    Custom manager for User model.
    
    Handles user creation with email instead of username.
    """
    
    def create_user(self, email, password=None, **extra_fields):
        """
        Create and save a regular User with the given email and password.
        """
        if not email:
            raise ValueError('The Email field must be set')
        
        email = self.normalize_email(email)
        user = self.model(email=email, **extra_fields)
        user.set_password(password)
        user.save(using=self._db)
        return user
    
    def create_superuser(self, email, password=None, **extra_fields):
        """
        Create and save a SuperUser with the given email and password.
        Superusers are automatically assigned the 'admin' role.
        """
        extra_fields.setdefault('is_staff', True)
        extra_fields.setdefault('is_superuser', True)
        extra_fields.setdefault('role', 'admin')
        extra_fields.setdefault('is_email_verified', True)
        
        if extra_fields.get('is_staff') is not True:
            raise ValueError('Superuser must have is_staff=True.')
        if extra_fields.get('is_superuser') is not True:
            raise ValueError('Superuser must have is_superuser=True.')
        
        return self.create_user(email, password, **extra_fields)


class User(UUIDMixin, AbstractBaseUser, PermissionsMixin):
    """
    Custom User model for LuizStores.
    
    Uses email for authentication instead of username.
    Has a role field to distinguish between buyer, seller, and admin.
    Uses UUID4 for primary key via UUIDMixin.
    """
    
    ROLE_CHOICES = (
        ('buyer', 'Buyer'),
        ('seller', 'Seller'),
        ('admin', 'Admin'),
    )
    
    email = models.EmailField(
        unique=True,
        max_length=255,
        help_text='User email address (used for login)'
    )
    
    # Profile fields (optional, can expand later)
    first_name = models.CharField(max_length=50, blank=True)
    last_name = models.CharField(max_length=50, blank=True)
    
    # Role-based access control
    role = models.CharField(
        max_length=10,
        choices=ROLE_CHOICES,
        default='buyer',
        help_text='User role determines permissions'
    )
    
    # Status flags
    is_active = models.BooleanField(
        default=True,
        help_text='Designates whether this user should be treated as active.'
    )
    is_staff = models.BooleanField(
        default=False,
        help_text='Designates whether the user can log into this admin site.'
    )
    is_email_verified = models.BooleanField(
        default=False,
        help_text='Designates whether the user has verified their email.'
    )
    
    # For sellers (Phase 2)
    is_seller_approved = models.BooleanField(
        default=False,
        help_text='Designates whether the seller has been approved by admin.'
    )
    
    # Timestamps
    date_joined = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    objects = UserManager()
    
    USERNAME_FIELD = 'email'
    REQUIRED_FIELDS = []  # Email is already required by USERNAME_FIELD
    
    class Meta:
        verbose_name = 'user'
        verbose_name_plural = 'users'
        ordering = ['-date_joined']
    
    def __str__(self):
        return self.email
    
    def get_full_name(self):
        """Return the first_name plus the last_name, with a space in between."""
        full_name = f'{self.first_name} {self.last_name}'.strip()
        return full_name or self.email
    
    def get_short_name(self):
        """Return the short name for the user."""
        return self.first_name or self.email.split('@')[0]
    
    @property
    def is_buyer(self):
        return self.role == 'buyer'
    
    @property
    def is_seller(self):
        return self.role == 'seller'
    
    @property
    def is_admin(self):
        return self.role == 'admin'
