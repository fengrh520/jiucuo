import os
import uuid
import threading
import docx
import subprocess
from PyPDF2 import PdfReader
from django.shortcuts import render, redirect
from django.http import JsonResponse, HttpResponse, FileResponse
from django.conf import settings
from django.views.decorators.csrf import csrf_exempt
from django.contrib.auth.decorators import login_required
from django.contrib.admin.views.decorators import staff_member_required
from django.utils import timezone
from datetime import timedelta
from .models import CorrectionLog, Dataset, ModelRecord, UserDictionary, DocumentTask
from .utils.nlp_core import CorrectionEngine
from django.core.files.base import ContentFile

# Global lock/thread tracker
TRAINING_THREAD = None
TENSORBOARD_PROCESS = None

def index(request):
    """Module A: Online Correction & Dashboard"""
    if request.method == 'POST':
        text = request.POST.get('text', '').strip()
        if not text:
            return JsonResponse({'error': 'Please enter text.'}, status=400)
        
        engine = CorrectionEngine.get_instance()
        
        # Determine which model to use (active one or default)
        # For now, using default or user selected
        # model_path = ...
        
        # Load User Dictionaries if logged in
        user_dicts = None
        if request.user.is_authenticated:
            user_dicts = request.user.dictionaries.all()
            
        fixed, details, diff = engine.infer(text, user_dictionaries=user_dicts)
        
        # Save Log
        log_entry = CorrectionLog(
            input_text=text,
            fixed_text=fixed,
            error_type_json=details
        )
        if request.user.is_authenticated:
            log_entry.user = request.user
        log_entry.save()
        
        return JsonResponse({
            'original': text,
            'fixed': fixed,
            'diff': diff,
            'details': details
        })

    # GET request: load recent tasks for authenticated users
    recent_tasks = []
    if request.user.is_authenticated:
        recent_tasks = DocumentTask.objects.filter(user=request.user).order_by('-created_at')[:5]
        
    return render(request, 'index.html', {'recent_tasks': recent_tasks})

@login_required
def clear_history(request):
    """Clear user's document tasks"""
    if request.method == 'POST':
        DocumentTask.objects.filter(user=request.user).delete()
        return JsonResponse({'status': 'success'})
    return JsonResponse({'status': 'error'}, status=400)

@login_required
def document_correction(request):
    """Module B: Document Upload & Correction"""
    if request.method == 'POST' and request.FILES.get('doc_file'):
        f = request.FILES['doc_file']
        
        # Create Task Record
        task = DocumentTask.objects.create(
            user=request.user,
            original_file=f,
            status='processing',
            progress=0
        )
        
        try:
            # Re-fetch file path from the model instance (it handles upload_to)
            file_path = task.original_file.path
            ext = os.path.splitext(file_path)[1].lower()
            
            engine = CorrectionEngine.get_instance()
            user_dicts = request.user.dictionaries.all()
            
            output_content = None
            output_path = None
            
            if ext == '.docx':
                doc = docx.Document(file_path)
                for para in doc.paragraphs:
                    if para.text.strip():
                        fixed, _, _ = engine.infer(para.text, user_dictionaries=user_dicts)
                        para.text = fixed # Replace in place
                
                # Save to a temporary path first, then save to model field
                temp_output = file_path.replace(ext, f"_corrected{ext}")
                doc.save(temp_output)
                
                with open(temp_output, 'rb') as corrected_f:
                    task.corrected_file.save(f"corrected_{f.name}", corrected_f)
                
            elif ext == '.pdf':
                reader = PdfReader(file_path)
                text_content = ""
                for page in reader.pages:
                    text_content += page.extract_text() + "\n"
                
                fixed_content = ""
                for line in text_content.split('\n'):
                    if line.strip():
                        fixed, _, _ = engine.infer(line, user_dictionaries=user_dicts)
                        fixed_content += fixed + "\n"
                
                task.corrected_file.save(f"{os.path.splitext(f.name)[0]}_corrected.txt", ContentFile(fixed_content.encode('utf-8')))
            
            else:
                # Plain text
                with open(file_path, 'r', encoding='utf-8') as f_in:
                    content = f_in.read()
                fixed, _, _ = engine.infer(content, user_dictionaries=user_dicts)
                task.corrected_file.save(f"{os.path.splitext(f.name)[0]}_corrected.txt", ContentFile(fixed.encode('utf-8')))

            # Update status
            task.status = 'completed'
            task.progress = 100
            task.save()

            return JsonResponse({'download_url': task.corrected_file.url})
            
        except Exception as e:
            task.status = 'failed'
            task.save()
            return JsonResponse({'error': str(e)}, status=500)

    return render(request, 'document.html')

@login_required
def train_model(request):
    """Module C: Model Training"""
    global TRAINING_THREAD
    
    if request.method == 'POST':
        # Check if thread is running
        if TRAINING_THREAD and TRAINING_THREAD.is_alive():
            return JsonResponse({'status': 'error', 'message': 'Training is already in progress.'})
            
        dataset_file = request.FILES.get('dataset_file')
        epochs = request.POST.get('epochs', 3)
        model_name = request.POST.get('model_name', 'Custom Model')
        version = request.POST.get('version', 'v1.0')
        
        if dataset_file:
            # Save dataset
            save_dir = os.path.join(settings.MEDIA_ROOT, 'datasets')
            os.makedirs(save_dir, exist_ok=True)
            file_path = os.path.join(save_dir, dataset_file.name)
            
            with open(file_path, 'wb+') as destination:
                for chunk in dataset_file.chunks():
                    destination.write(chunk)
            
            Dataset.objects.create(file=f'datasets/{dataset_file.name}', description="Web Upload")
            
            # Prepare Output
            model_id = uuid.uuid4().hex[:8]
            output_dir = os.path.join(settings.MEDIA_ROOT, 'models', f"macbert_finetuned_{model_id}")
            os.makedirs(output_dir, exist_ok=True)
            log_file = os.path.join(output_dir, 'train.log')
            
            # Record in DB
            ModelRecord.objects.create(
                name=model_name,
                version=version,
                save_path=output_dir,
                base_model="macbert-base",
                description=f"Trained by {request.user.username}"
            )
            
            # Start Thread
            engine = CorrectionEngine.get_instance()
            TRAINING_THREAD = threading.Thread(
                target=engine.train_fine_tune,
                args=(file_path, output_dir, log_file)
            )
            TRAINING_THREAD.start()
            
            return JsonResponse({
                'status': 'started', 
                'model_id': model_id,
                'log_url': f'/core/get_log/{model_id}/'
            })
            
    return render(request, 'train.html')

def get_log(request, model_id):
    """Poll logs"""
    # Find model record or just look in dir
    # Assuming dir naming convention
    log_path = os.path.join(settings.MEDIA_ROOT, 'models', f"macbert_finetuned_{model_id}", 'train.log')
    
    if os.path.exists(log_path):
        with open(log_path, 'r', encoding='utf-8') as f:
            lines = f.readlines()
        return JsonResponse({'logs': lines[-50:]}) # Return last 50 lines
    return JsonResponse({'logs': ['Waiting for logs...']})

@login_required
def launch_tensorboard(request):
    """Launch TensorBoard in background"""
    global TENSORBOARD_PROCESS
    
    # Check if already running
    if TENSORBOARD_PROCESS and TENSORBOARD_PROCESS.poll() is None:
        return JsonResponse({'status': 'running', 'url': 'http://localhost:6006'})
        
    log_dir = os.path.join(settings.MEDIA_ROOT, 'models')
    try:
        # Launch tensorboard
        # Note: This is a simple implementation. In production, use a proper service manager.
        # Ensure 'tensorboard' is in PATH or venv
        tb_cmd = [
            os.path.join(settings.BASE_DIR, 'venv', 'Scripts', 'tensorboard.exe'),
            '--logdir', log_dir,
            '--port', '6006',
            '--host', '0.0.0.0'
        ]
        
        TENSORBOARD_PROCESS = subprocess.Popen(
            tb_cmd,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE
        )
        
        return JsonResponse({'status': 'started', 'url': 'http://localhost:6006'})
    except Exception as e:
        return JsonResponse({'status': 'error', 'message': str(e)}, status=500)

@staff_member_required
def admin_chart_data(request):
    """API for Admin Dashboard Charts"""
    # 1. Pie Chart: Error Types distribution (last 100 logs)
    logs = CorrectionLog.objects.order_by('-created_at')[:100]
    error_counts = {}
    for log in logs:
        details = log.error_type_json
        if isinstance(details, list):
            for err in details:
                # Assuming err has 'type' or just use the corrected word as type?
                # User requirement: "One-click switch is_active status".
                # Let's just set to True for selected.
                etype = err.get('type', 'General')
                error_counts[etype] = error_counts.get(etype, 0) + 1
    
    pie_data = [{'name': k, 'value': v} for k, v in error_counts.items()]
    if not pie_data:
         pie_data = [{'name': 'No Data', 'value': 0}]

    # 2. Line Chart: Request frequency (last 7 days)
    today = timezone.now().date()
    line_dates = []
    line_values = []
    for i in range(6, -1, -1):
        date = today - timedelta(days=i)
        count = CorrectionLog.objects.filter(created_at__date=date).count()
        line_dates.append(date.strftime('%m-%d'))
        line_values.append(count)

    return JsonResponse({
        'pie_data': pie_data,
        'line_dates': line_dates,
        'line_values': line_values
    })
