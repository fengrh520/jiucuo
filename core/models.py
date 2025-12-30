from django.db import models
from django.contrib.auth.models import AbstractUser

class User(AbstractUser):
    """Custom User model with extended profile fields"""
    avatar = models.ImageField(upload_to='avatars/', null=True, blank=True, verbose_name="Avatar")
    nickname = models.CharField(max_length=50, blank=True, verbose_name="Nickname")
    api_key = models.CharField(max_length=64, blank=True, null=True, unique=True, verbose_name="API Key")
    cloud_api_config = models.JSONField(default=dict, blank=True, verbose_name="Cloud API Config")

    def __str__(self):
        return self.username

class UserDictionary(models.Model):
    """Custom Dictionary for user-specific rules"""
    ACTION_CHOICES = (
        ('ignore', 'Ignore (Whitelist)'),
        ('force', 'Force Correct'),
    )
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='dictionaries')
    phrase = models.CharField(max_length=100, verbose_name="Phrase")
    action_type = models.CharField(max_length=20, choices=ACTION_CHOICES, default='ignore', verbose_name="Action Type")
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        unique_together = ('user', 'phrase')
        verbose_name = "User Dictionary"
        verbose_name_plural = "User Dictionaries"

    def __str__(self):
        return f"{self.phrase} ({self.get_action_type_display()})"

class Dataset(models.Model):
    """Uploaded datasets for training"""
    file = models.FileField(upload_to='datasets/', verbose_name="Dataset File")
    description = models.CharField(max_length=255, blank=True, verbose_name="Description")
    row_count = models.IntegerField(default=0, verbose_name="Row Count")
    created_at = models.DateTimeField(auto_now_add=True, verbose_name="Upload Time")

    def __str__(self):
        return self.file.name

class ModelRecord(models.Model):
    """Records of trained models"""
    name = models.CharField(max_length=100, verbose_name="Model Name")
    version = models.CharField(max_length=20, default='v1.0', verbose_name="Version")
    description = models.TextField(blank=True, verbose_name="Description")
    domain = models.CharField(max_length=50, default='General', verbose_name="Domain")
    save_path = models.CharField(max_length=255, verbose_name="Save Path")
    base_model = models.CharField(max_length=100, default='hfl/chinese-macbert-base', verbose_name="Base Model")
    accuracy = models.FloatField(default=0.0, verbose_name="Accuracy")
    is_active = models.BooleanField(default=False, verbose_name="Is Active")
    created_at = models.DateTimeField(auto_now_add=True, verbose_name="Training Time")

    def __str__(self):
        return f"{self.name} ({self.version})"

class CorrectionLog(models.Model):
    """History of corrections"""
    user = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, blank=True, related_name='logs')
    input_text = models.TextField(verbose_name="Input Text")
    fixed_text = models.TextField(verbose_name="Fixed Text")
    error_type_json = models.JSONField(default=dict, verbose_name="Error Details")
    created_at = models.DateTimeField(auto_now_add=True, verbose_name="Time")

    def __str__(self):
        return f"{self.input_text[:20]} -> {self.fixed_text[:20]}"

class DocumentTask(models.Model):
    """Document correction tasks"""
    STATUS_CHOICES = (
        ('pending', 'Pending'),
        ('processing', 'Processing'),
        ('completed', 'Completed'),
        ('failed', 'Failed'),
    )
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='document_tasks', verbose_name="User")
    original_file = models.FileField(upload_to='uploads/originals/', verbose_name="Original File")
    corrected_file = models.FileField(upload_to='uploads/corrected/', null=True, blank=True, verbose_name="Corrected File")
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='pending', verbose_name="Status")
    progress = models.IntegerField(default=0, verbose_name="Progress")
    created_at = models.DateTimeField(auto_now_add=True, verbose_name="Created At")

    class Meta:
        ordering = ['-created_at']
        verbose_name = "Document Task"
        verbose_name_plural = "Document Tasks"

    def __str__(self):
        return f"{self.original_file.name} ({self.get_status_display()})"
