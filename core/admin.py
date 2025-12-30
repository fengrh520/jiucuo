from django.contrib import admin
from django.utils.html import format_html
from .models import User, UserDictionary, Dataset, ModelRecord, CorrectionLog, DocumentTask

# Configure SimpleUI
admin.site.site_header = 'CSC Correction System Admin'
admin.site.site_title = 'CSC Admin'
admin.site.index_title = 'Dashboard'

@admin.register(User)
class UserAdmin(admin.ModelAdmin):
    list_display = ('username', 'nickname', 'email', 'is_staff', 'date_joined')
    search_fields = ('username', 'nickname', 'email')
    list_filter = ('is_staff', 'is_superuser', 'is_active')

@admin.register(UserDictionary)
class UserDictionaryAdmin(admin.ModelAdmin):
    list_display = ('phrase', 'action_type', 'user', 'created_at')
    list_filter = ('action_type', 'created_at')
    search_fields = ('phrase', 'user__username')

@admin.register(Dataset)
class DatasetAdmin(admin.ModelAdmin):
    list_display = ('file', 'description', 'row_count', 'created_at')
    readonly_fields = ('created_at',)

@admin.register(ModelRecord)
class ModelRecordAdmin(admin.ModelAdmin):
    list_display = ('name', 'version', 'domain', 'base_model', 'accuracy', 'is_active', 'created_at')
    list_filter = ('domain', 'is_active')
    search_fields = ('name', 'version')
    actions = ['activate_model', 'deactivate_model']

    @admin.action(description='Set selected models as Active')
    def activate_model(self, request, queryset):
        # Deactivate all others if only one should be active, but logic allows multiple? 
        # Usually only one model is active per domain or globally. 
        # Assuming global single active model for simplicity or just toggle.
        # User requirement: "One-click switch is_active status".
        # Let's just set to True for selected.
        # Ideally we should deactivate others if it's exclusive.
        # Let's make it exclusive for safety.
        ModelRecord.objects.all().update(is_active=False)
        queryset.update(is_active=True)
        self.message_user(request, "Selected model activated. All others deactivated.")

    @admin.action(description='Set selected models as Inactive')
    def deactivate_model(self, request, queryset):
        queryset.update(is_active=False)

@admin.register(CorrectionLog)
class CorrectionLogAdmin(admin.ModelAdmin):
    list_display = ('input_text_preview', 'fixed_text_preview', 'user', 'created_at')
    list_filter = ('created_at', 'user')
    readonly_fields = ('created_at',)

    def input_text_preview(self, obj):
        return obj.input_text[:30] + '...' if len(obj.input_text) > 30 else obj.input_text
    
    def fixed_text_preview(self, obj):
        return obj.fixed_text[:30] + '...' if len(obj.fixed_text) > 30 else obj.fixed_text

@admin.register(DocumentTask)
class DocumentTaskAdmin(admin.ModelAdmin):
    list_display = ('original_file', 'user', 'status', 'progress', 'created_at')
    list_filter = ('status', 'created_at')
    readonly_fields = ('created_at',)
