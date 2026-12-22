from django.contrib import admin
from django.contrib.auth.admin import UserAdmin
from django.contrib.auth.models import User
from .models import Team, UserTeam, UserProfile


class UserTeamInline(admin.TabularInline):
    model = UserTeam
    extra = 1
    autocomplete_fields = ("user",)
    fields = ("user", "role")


class UserProfileInline(admin.StackedInline):
    model = UserProfile
    extra = 1
    max_num = 1
    can_delete = False


class UserTeamForUserInline(admin.TabularInline):
    model = UserTeam
    extra = 1
    autocomplete_fields = ("team",)
    fields = ("team", "role")


@admin.register(Team)
class TeamAdmin(admin.ModelAdmin):
    list_display = ("name", "description")
    search_fields = ("name", "description")
    inlines = (UserTeamInline,)


@admin.register(UserTeam)
class UserTeamAdmin(admin.ModelAdmin):
    list_display = ("user", "role", "team")
    list_filter = ("team", "role")
    search_fields = (
        "user__username",
        "user__first_name",
        "user__last_name",
        "team__name",
    )
    autocomplete_fields = ("user", "team")


@admin.register(UserProfile)
class UserProfileAdmin(admin.ModelAdmin):
    list_display = ("user", "picture", "feminine_role")
    search_fields = ("user__username", "user__first_name", "user__last_name")
    autocomplete_fields = ("user",)


admin.site.unregister(User)


@admin.register(User)
class MemberUserAdmin(UserAdmin):
    inlines = (UserProfileInline, UserTeamForUserInline)
