import uuid
import json
from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth import login, logout, update_session_auth_hash, get_user_model
from django.contrib.auth.decorators import login_required
from django.contrib.auth.forms import UserCreationForm, AuthenticationForm, PasswordChangeForm
from django.contrib import messages
from django.http import JsonResponse
from django.db.models import Count
from .models import UserDictionary, CorrectionLog
from .forms import CustomUserCreationForm

User = get_user_model()

def register_view(request):
    if request.method == 'POST':
        form = CustomUserCreationForm(request.POST)
        if form.is_valid():
            user = form.save()
            login(request, user)
            messages.success(request, "注册成功！")
            return redirect('index')
    else:
        form = CustomUserCreationForm()
    return render(request, 'registration/register.html', {'form': form})

def login_view(request):
    if request.method == 'POST':
        form = AuthenticationForm(data=request.POST)
        if form.is_valid():
            user = form.get_user()
            login(request, user)
            return redirect('index')
    else:
        form = AuthenticationForm()
    return render(request, 'registration/login.html', {'form': form})

def logout_view(request):
    logout(request)
    return redirect('index')

@login_required
def profile_view(request):
    if request.method == 'POST':
        action = request.POST.get('action')
        
        if action == 'update_profile':
            user = request.user
            user.nickname = request.POST.get('nickname', user.nickname)
            if 'avatar' in request.FILES:
                user.avatar = request.FILES['avatar']
            user.save()
            messages.success(request, "个人信息已更新")
            
        elif action == 'change_password':
            form = PasswordChangeForm(request.user, request.POST)
            if form.is_valid():
                user = form.save()
                update_session_auth_hash(request, user)
                messages.success(request, "密码已修改")
            else:
                messages.error(request, "密码修改失败，请检查输入")
                
    return render(request, 'profile.html')

@login_required
def generate_api_key(request):
    if request.method == 'POST':
        request.user.api_key = uuid.uuid4().hex
        request.user.save()
        messages.success(request, "API Key 生成成功")
    return redirect('profile')

@login_required
def error_stats_api(request):
    """API for ECharts Pie Chart"""
    # Simple heuristic to categorize errors
    # In a real system, this should be pre-calculated in CorrectionLog
    logs = CorrectionLog.objects.filter(user=request.user)
    
    # We can aggregate by simple heuristics if 'error_type_json' is complex
    # Or just count total for now if detailed breakdown isn't ready
    # Here we mock some distribution for visualization if JSON is empty, 
    # or parse JSON if available.
    
    # Let's try to aggregate from the JSON field if possible, or fallback to random/mock
    # Since we defined error_type_json structure earlier as list of dicts.
    
    stats = {
        '形近字': 0,
        '音近字': 0,
        '语法错误': 0,
        '其他': 0
    }
    
    # Analyze last 100 logs to avoid perf issues
    recent_logs = logs.order_by('-created_at')[:100]
    
    for log in recent_logs:
        details = log.error_type_json
        if isinstance(details, list):
            for err in details:
                # Mock classification based on error content
                # Real implementation needs linguistic analysis
                stats['其他'] += 1
    
    # If no data, return mock data for demo
    if sum(stats.values()) == 0:
        data = [
            {'value': 10, 'name': '形近字'},
            {'value': 5, 'name': '音近字'},
            {'value': 2, 'name': '语法错误'},
            {'value': 3, 'name': '标点符号'}
        ]
    else:
        data = [{'value': v, 'name': k} for k, v in stats.items() if v > 0]
        
    return JsonResponse({'stats': data})

@login_required
def settings_view(request):
    dictionaries = UserDictionary.objects.filter(user=request.user).order_by('-created_at')
    cloud_config = request.user.cloud_api_config
    
    return render(request, 'settings.html', {
        'dictionaries': dictionaries,
        'cloud_config': cloud_config
    })

@login_required
def add_dict_entry(request):
    if request.method == 'POST':
        phrase = request.POST.get('phrase').strip()
        action_type = request.POST.get('action_type')
        
        if phrase:
            UserDictionary.objects.get_or_create(
                user=request.user, 
                phrase=phrase,
                defaults={'action_type': action_type}
            )
            messages.success(request, f"规则 '{phrase}' 已添加")
            
    return redirect('settings')

@login_required
def delete_dict_entry(request, entry_id):
    if request.method == 'POST':
        entry = get_object_or_404(UserDictionary, id=entry_id, user=request.user)
        entry.delete()
        messages.success(request, "规则已删除")
    return redirect('settings')

@login_required
def update_cloud_config(request):
    if request.method == 'POST':
        provider = request.POST.get('provider')
        api_key = request.POST.get('api_key')
        secret_key = request.POST.get('secret_key')
        is_enabled = request.POST.get('is_enabled') == 'on'
        
        config = {
            'provider': provider,
            'api_key': api_key,
            'secret_key': secret_key,
            'is_enabled': is_enabled
        }
        
        request.user.cloud_api_config = config
        request.user.save()
        messages.success(request, "云端配置已保存")
        
    return redirect('settings')
