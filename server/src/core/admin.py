from django.contrib import admin
from django.contrib.auth.admin import UserAdmin as BaseUserAdmin
from core.models import User


class UserAdmin(BaseUserAdmin):
    ordering = ("id",)
    list_display = (
        "id",
        "discord_id",
        "is_active",
    )
    search_fields = ("discord_id",)

    fieldsets = (
        (None, {"fields": ("discord_id", "password")}),
        (
            "Info",
            {
                "fields": (
                    "first_name",
                    "last_name",
                )
            },
        ),
    )


admin.site.register(User, UserAdmin)
