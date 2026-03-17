"""
Admin configuration for authentication app.
"""

from django.contrib import admin
from django.contrib.auth import get_user_model
from django.contrib.auth.admin import UserAdmin as BaseUserAdmin

User = get_user_model()


@admin.register(User)
class UserAdmin(BaseUserAdmin):
    """
    Custom admin for User model.
    """

    list_display = [
        "email",
        "role",
        "is_email_verified",
        "is_seller_approved",
        "is_active",
        "is_staff",
        "date_joined",
    ]

    list_filter = [
        "role",
        "is_email_verified",
        "is_seller_approved",
        "is_active",
        "is_staff",
    ]

    search_fields = ["email", "first_name", "last_name"]

    ordering = ["-date_joined"]

    # Fields to display when viewing/editing a user
    fieldsets = (
        (None, {"fields": ("email", "password")}),
        ("Personal Info", {"fields": ("first_name", "last_name")}),
        (
            "Role & Status",
            {"fields": ("role", "is_email_verified", "is_seller_approved")},
        ),
        (
            "Permissions",
            {
                "fields": (
                    "is_active",
                    "is_staff",
                    "is_superuser",
                    "groups",
                    "user_permissions",
                )
            },
        ),
        ("Important Dates", {"fields": ("last_login", "date_joined")}),
    )

    # Fields to display when adding a new user
    add_fieldsets = (
        (
            None,
            {
                "classes": ("wide",),
                "fields": ("email", "password1", "password2", "role"),
            },
        ),
    )

    readonly_fields = ["date_joined", "last_login"]

    # Actions
    actions = ["approve_sellers", "verify_emails"]

    @admin.action(description="Approve selected sellers")
    def approve_sellers(self, request, queryset):
        """Bulk approve sellers."""
        count = queryset.filter(role="seller").update(is_seller_approved=True)
        self.message_user(request, f"{count} seller(s) approved.")

    @admin.action(description="Verify emails for selected users")
    def verify_emails(self, request, queryset):
        """Bulk verify emails."""
        count = queryset.update(is_email_verified=True)
        self.message_user(request, f"{count} email(s) verified.")
