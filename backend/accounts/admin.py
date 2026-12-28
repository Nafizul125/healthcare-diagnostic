from django.contrib import admin
from django.contrib.auth.admin import UserAdmin

from .models import Branch, User

admin.site.register(Branch)


@admin.register(User)
class AppUserAdmin(UserAdmin):
    list_display = ["username", "role", "branch", "is_active"]
    list_filter = ["role", "branch"]
    fieldsets = UserAdmin.fieldsets + (("Clinic", {"fields": ("role", "branch", "phone")}),)
