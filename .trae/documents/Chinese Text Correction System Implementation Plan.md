# Implementation Plan: Django + MySQL + PyCorrector Chinese Text Correction System

This plan addresses the requirements for a Graduation Design project running on a **GTX 1650 (4GB VRAM)**.

## 1. Project Initialization & Configuration

* **Structure**: Create a standard Django project `csc_project` with a main app `core`.

* **Dependencies**: Generate `requirements.txt` including `django`, `mysqlclient`, `pycorrector`, `transformers`, `torch`, `accelerate` (required for `TrainingArguments`).

* **Settings (`settings.py`)**:

  * Configure **MySQL** database connection.

  * Set `HF_ENDPOINT = 'https://hf-mirror.com'` for model downloading.

  * Configure `MEDIA_ROOT` for storing datasets and trained models.

  * Add `core` to `INSTALLED_APPS`.

## 2. Database Models (`core/models.py`)

* **`User`**: Use Django's built-in `AbstractUser` (or link to it).

* **`Dataset`**: Stores metadata for uploaded training data (`file_path`, `description`, `upload_time`).

* **`ModelRecord`**: Tracks trained models (`model_name`, `save_path`, `accuracy`, `is_active`).

* **`CorrectionLog`**: Logs user queries for history (`input_text`, `fixed_text`, `diff_html`, `created_at`).

## 3. NLP Core & Low VRAM Optimization (`core/utils/nlp_core.py`)

This is the most critical module.

* **Data Converter**: Helper to convert uploaded JSON (`SIGHAN` format) to `src [SEP] trg` or TSV format for training.

* **`CorrectionEngine`** **Class**:

  * **Inference**: Wraps `pycorrector.MacBert4Csc` to load either the default model or a locally trained model. Returns text and HTML diffs.

  * **Training (`train_fine_tune`)**:

    * **Framework**: Use `transformers.Trainer` directly to ensure precise control over memory.

    * **VRAM Optimization**:

      * `per_device_train_batch_size=2` (Strict 4GB limit).

      * `gradient_accumulation_steps=8` (Effective batch size = 16).

      * `fp16=True` (Mixed precision to save memory).

      * `gradient_checkpointing=True` (Trade compute for memory).

    * **Callback**: Custom callback to write training logs to a file for the frontend to poll.

## 4. Business Logic & Views (`core/views.py`)

* **Online Correction**:

  * `POST` API to accept text.

  * Call `CorrectionEngine`.

  * Save result to `CorrectionLog`.

  * Return JSON with diffs.

* **Document Upload**:

  * Handle `.docx` and `.pdf` uploads.

  * Parse text, split into sentences (max 128 chars).

  * Batch correct and re-assemble.

* **Model Training**:

  * `POST` to start training (Async Thread).

  * Triggers data conversion -> Tokenization -> Training Loop.

  * `GET` to poll training logs.

## 5. Frontend (`templates/`)

* **`base.html`**: Bootstrap 5 layout with navigation.

* **`index.html`**:

  * Split view: Input Text vs Corrected Text.

  * Real-time or On-click correction button.

  * Visual Diff display (Red strike-through for errors, Green for corrections).

* **`train.html`**:

  * File upload for Datasets.

  * Form for training parameters (Epochs, LR).

  * Terminal-like window to show real-time training logs.

## 6. Execution Steps

1. **Environment**: Create `requirements.txt`.
2. **Project Setup**: Initialize Django project and app.
3. **Code Implementation**:

   * `settings.py` & `models.py`.

   * `core/utils/nlp_core.py` (The heavy lifter).

   * `core/views.py` & `urls.py`.

   * `templates`.
4. **Scripts**: `convert_data.py` to prepare the sample data.

<br />

<br />

<br />

<br />

