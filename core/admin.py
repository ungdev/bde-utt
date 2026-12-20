from django.contrib import admin
from django.utils.html import strip_tags
from django.utils.text import Truncator
from .models import Setting, Page, TextArea, TextEditLog


admin.site.site_header = "Administration du BDE UTT"
admin.site.site_title = "Administration du BDE UTT"
admin.site.index_title = "Gestion du site"


@admin.register(Setting)
class SettingAdmin(admin.ModelAdmin):
    list_display = ("key", "value")
    list_display_links = ("key",)
    list_editable = ("value",)
    search_fields = ("key", "value")


class TextAreaInline(admin.TabularInline):
    model = TextArea
    fields = ("key", "content")
    readonly_fields = ("key",)
    extra = 0
    can_delete = False

    def has_add_permission(self, request, obj=None):
        return False


@admin.register(Page)
class PageAdmin(admin.ModelAdmin):
    list_display = ("path", "title", "under_construction")
    list_display_links = ("path",)
    list_editable = ("under_construction",)
    list_filter = ("under_construction",)
    search_fields = ("path", "title", "description", "seo_title", "seo_description")
    readonly_fields = ("path",)
    inlines = (TextAreaInline,)
    fieldsets = (
        (
            "Contenu affiché",
            {
                "fields": ("path", "title", "description", "under_construction"),
            },
        ),
        (
            "Référencement",
            {
                "classes": ("collapse",),
                "fields": (
                    "seo_title",
                    "seo_description",
                    "seo_canonical_url",
                    "seo_og_title",
                    "seo_og_description",
                    "seo_og_type",
                    "seo_og_image",
                ),
            },
        ),
    )


@admin.register(TextArea)
class TextAreaAdmin(admin.ModelAdmin):
    list_display = ("key", "page", "content_preview")
    list_display_links = ("key",)
    list_filter = ("page__path",)
    search_fields = ("key", "content", "page__path")
    readonly_fields = ("key", "page")

    @admin.display(description="Contenu")
    def content_preview(self, obj):
        return Truncator(strip_tags(obj.content)).chars(100)

    def has_add_permission(self, request):
        return False

    def has_delete_permission(self, request, obj=None):
        return False


@admin.register(TextEditLog)
class TextEditLogAdmin(admin.ModelAdmin):
    list_display = (
        "created_at",
        "changed_by",
        "operation",
        "target_model",
        "target_label",
        "field_name",
        "old_value_preview",
        "new_value_preview",
    )
    list_filter = ("operation", "target_model", "created_at")
    search_fields = (
        "changed_by__username",
        "target_label",
        "field_name",
        "old_value",
        "new_value",
    )
    date_hierarchy = "created_at"
    ordering = ("-created_at", "-pk")
    readonly_fields = (
        "created_at",
        "changed_by",
        "operation",
        "target_model",
        "target_id",
        "target_label",
        "field_name",
        "old_value",
        "new_value",
    )
    fields = readonly_fields

    @admin.display(description="Avant")
    def old_value_preview(self, obj):
        return Truncator(obj.old_value).chars(80)

    @admin.display(description="Après")
    def new_value_preview(self, obj):
        return Truncator(obj.new_value).chars(80)

    def has_add_permission(self, request):
        return False

    def has_change_permission(self, request, obj=None):
        return False

    def has_delete_permission(self, request, obj=None):
        return False
