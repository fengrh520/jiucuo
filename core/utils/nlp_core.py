import os
import json
import torch
import threading
import traceback
import difflib
import re
import requests
import concurrent.futures
from torch.utils.data import Dataset
from transformers import (
    BertTokenizer, 
    BertForMaskedLM, 
    Trainer, 
    TrainingArguments
)
from pycorrector.macbert.macbert_corrector import MacBertCorrector

# Import models lazily to avoid circular import if needed, or import at top if safe.
# Assuming standard django setup, models can be imported inside methods or top if AppRegistryReady.
# We'll use local imports inside methods where appropriate or try/except block.

class CSCDataset(Dataset):
    def __init__(self, data_path, tokenizer, max_len=128):
        self.data = []
        self.tokenizer = tokenizer
        self.max_len = max_len
        
        # Load data (expecting JSON list of dicts or TSV)
        # JSON format: [{"original_text": "...", "correct_text": "..."}, ...]
        try:
            with open(data_path, 'r', encoding='utf-8') as f:
                if data_path.endswith('.json'):
                    data = json.load(f)
                    for item in data:
                        if 'original_text' in item and 'correct_text' in item:
                            self.data.append((item['original_text'], item['correct_text']))
                else:
                    for line in f:
                        parts = line.strip().split('\t')
                        if len(parts) >= 2:
                            self.data.append((parts[0], parts[1]))
        except Exception as e:
            print(f"Error loading dataset: {e}")

    def __len__(self):
        return len(self.data)

    def __getitem__(self, idx):
        src, trg = self.data[idx]
        inputs = self.tokenizer(
            src, 
            max_length=self.max_len, 
            truncation=True, 
            padding='max_length',
            return_tensors='pt'
        )
        targets = self.tokenizer(
            trg, 
            max_length=self.max_len, 
            truncation=True, 
            padding='max_length',
            return_tensors='pt'
        )
        
        input_ids = inputs['input_ids'].squeeze()
        attention_mask = inputs['attention_mask'].squeeze()
        labels = targets['input_ids'].squeeze()
        
        # Set padding labels to -100 to ignore in loss calculation
        labels[labels == self.tokenizer.pad_token_id] = -100
        
        return {
            'input_ids': input_ids,
            'attention_mask': attention_mask,
            'labels': labels
        }

class CloudCorrector:
    """Hidden Feature: Cloud-assisted correction"""
    def __init__(self, api_key=None):
        self.api_key = api_key
        # Placeholder endpoint - replace with real one if available
        self.endpoint = "https://api.example.com/csc/v1/correct"

    def correct(self, text):
        if not self.api_key:
            return None
        try:
            # Simulation of a cloud call
            # In production, use requests.post(self.endpoint, json={'text': text}, headers={...})
            return None 
        except Exception as e:
            print(f"Cloud API Error: {e}")
            return None

class CorrectionEngine:
    _instance = None
    _lock = threading.Lock()
    
    def __init__(self):
        self.default_model_name = "hfl/chinese-macbert-base"
        self.current_model_path = None
        self.corrector = None
        self._load_model() # Initial load
    
    @classmethod
    def get_instance(cls):
        if not cls._instance:
            with cls._lock:
                if not cls._instance:
                    cls._instance = cls()
        return cls._instance

    def _load_model(self):
        """
        Dynamic Loading: Check DB for active model.
        """
        try:
            from core.models import ModelRecord
            # Get the most recently created active model
            active_model = ModelRecord.objects.filter(is_active=True).order_by('-created_at').first()
            
            new_path = None
            if active_model and os.path.exists(active_model.save_path):
                new_path = active_model.save_path
            
            # Reload if path changed or not initialized
            if new_path != self.current_model_path or self.corrector is None:
                print(f"Loading model from: {new_path if new_path else 'Default'}")
                if new_path:
                    self.corrector = MacBertCorrector(model_name_or_path=new_path)
                    self.current_model_path = new_path
                else:
                    self.corrector = MacBertCorrector() # Default
                    self.current_model_path = None
        except Exception as e:
            print(f"Model Loading Error: {e}")
            if self.corrector is None:
                self.corrector = MacBertCorrector() # Fallback

    def apply_user_dict(self, text, details, user_dictionaries):
        """
        Post-processing Protection: Revert changes if they conflict with UserDictionary.
        Returns: (new_details)
        """
        if not user_dictionaries:
            return details
            
        final_details = []
        for err in details:
            # err: (wrong, right, pos)
            # wrong: the character in original text
            # right: the suggested correction
            # pos: index in original text
            
            is_ignored = False
            for rule in user_dictionaries:
                if rule.action_type == 'ignore':
                    # Find all occurrences of the phrase in text
                    for match in re.finditer(re.escape(rule.phrase), text):
                        p_start, p_end = match.span()
                        # If error position is within this phrase, ignore it
                        if err[2] >= p_start and err[2] < p_end:
                            is_ignored = True
                            break
                if is_ignored: break
            
            if not is_ignored:
                final_details.append(err)
        
        return final_details

    def infer(self, text, model_path=None, user_dictionaries=None, cloud_config=None):
        """
        Run inference using PyCorrector's MacBertCorrector.
        Returns: (corrected_text, diff_list, diff_html)
        """
        try:
            # 1. Dynamic Model Check (Refresh before inference if needed, or periodically)
            # For performance, maybe don't hit DB every time? 
            # But requirement says "real-time detect". Let's do it safely.
            self._load_model()
            
            # 2. Local Inference
            # MacBertCorrector.correct returns dict: {'source': s, 'target': c, 'errors': e}
            # errors list of [wrong, right, begin_pos, end_pos] in newer pycorrector?
            # Or [wrong, right, pos] in older?
            # Let's inspect pycorrector source or assume standard output.
            # MacBertCorrector.correct() -> {'errors': [['错', '对', 0]]} usually.
            
            result = self.corrector.correct(text)
            details = result['errors'] # List of [wrong, right, pos]
            
            # 3. Cloud Assistance (Hidden Feature)
            if cloud_config and cloud_config.get('cloud_api_enabled'):
                # Concurrent call
                with concurrent.futures.ThreadPoolExecutor() as executor:
                    future = executor.submit(CloudCorrector(cloud_config.get('api_key')).correct, text)
                    try:
                        cloud_res = future.result(timeout=2) # 2s timeout
                        if cloud_res:
                            # Merge logic (Complex, skipping for now, just log or use as reference)
                            pass
                    except:
                        pass

            # 4. Post-Processing Protection
            # MacBert output 'target' is already corrected. We need to revert if needed.
            # It's safer to reconstruct from 'details'.
            
            # details structure from pycorrector: [[wrong, right, start_idx], ...]
            # Ensure format is [wrong, right, pos]
            formatted_details = []
            for item in details:
                if len(item) >= 3:
                    formatted_details.append(item[:3])
            
            # Apply protection
            filtered_details = self.apply_user_dict(text, formatted_details, user_dictionaries)
            
            # Reconstruct corrected text
            new_corrected = list(text)
            # Sort by pos descending
            filtered_details.sort(key=lambda x: x[2], reverse=True)
            
            for wrong, right, pos in filtered_details:
                # Double check alignment
                if pos < len(new_corrected) and new_corrected[pos] == wrong:
                    new_corrected[pos] = right
            
            corrected_text = "".join(new_corrected)
            
            # 5. Generate Output
            diff_html = difflib.HtmlDiff().make_table(
                text.splitlines(), 
                corrected_text.splitlines(), 
                context=True, 
                numlines=0
            )
            
            simple_details = []
            for item in filtered_details:
                simple_details.append({
                    'wrong': item[0],
                    'right': item[1],
                    'pos': item[2]
                })
            
            return corrected_text, simple_details, diff_html
            
        except Exception as e:
            print(f"Inference Error: {e}")
            import traceback
            traceback.print_exc()
            return text, [], str(e)

    def train_fine_tune(self, data_path, output_dir, log_file_path):
        """
        Runs training process. Meant to be called in a thread.
        """
        def log(msg):
            try:
                with open(log_file_path, 'a', encoding='utf-8') as f:
                    f.write(msg + "\n")
            except:
                pass
            print(msg) # Also print to console
        
        try:
            log("=== Starting Training Process ===")
            log(f"Data: {data_path}")
            log(f"Output: {output_dir}")
            
            log("Loading Tokenizer and Base Model (MacBERT)...")
            tokenizer = BertTokenizer.from_pretrained("hfl/chinese-macbert-base")
            model = BertForMaskedLM.from_pretrained("hfl/chinese-macbert-base")
            
            log("Processing Dataset...")
            dataset = CSCDataset(data_path, tokenizer)
            if len(dataset) == 0:
                raise ValueError("Dataset is empty! Check format.")
            
            train_size = int(0.9 * len(dataset))
            val_size = len(dataset) - train_size
            if val_size == 0 and len(dataset) > 0:
                train_size = len(dataset)
                val_size = 0
                train_dataset = dataset
                val_dataset = None
            else:
                train_dataset, val_dataset = torch.utils.data.random_split(dataset, [train_size, val_size])
            
            log(f"Training samples: {train_size}, Validation samples: {val_size}")
            
            # CRITICAL: LOW VRAM CONFIGURATION
            log("Configuring Training Arguments for GTX 1650 (4GB)...")
            training_args = TrainingArguments(
                output_dir=output_dir,
                num_train_epochs=3,
                per_device_train_batch_size=2,      # Small batch size
                gradient_accumulation_steps=8,      # Accumulate to simulate batch=16
                fp16=True,                          # Mixed precision
                learning_rate=5e-5,
                save_strategy="epoch",
                logging_steps=10,
                eval_strategy="no" if val_size == 0 else "epoch",
                save_total_limit=1,
                dataloader_pin_memory=False,        # Save host RAM
                gradient_checkpointing=False,       # Can enable if OOM, but 2 batch size + fp16 usually fits
                report_to="none"                    # Disable wandb etc
            )
            
            trainer = Trainer(
                model=model,
                args=training_args,
                train_dataset=train_dataset,
                eval_dataset=val_dataset,
            )
            
            log("Training Started... This may take a while.")
            trainer.train()
            
            log("Saving Final Model...")
            model.save_pretrained(output_dir)
            tokenizer.save_pretrained(output_dir)
            
            log("=== Training Completed Successfully! ===")
            
        except Exception as e:
            log(f"CRITICAL ERROR: {str(e)}")
            log(traceback.format_exc())
