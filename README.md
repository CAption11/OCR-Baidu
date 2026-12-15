# Unlimited OCR Workstation

Google Colab notebook for batch OCR using the official `baidu/Unlimited-OCR` model.

## Run
1. Open `Unlimited_OCR_Workstation.ipynb` in Google Colab.
2. Select Runtime → Change runtime type → GPU.
3. Choose an Ampere-or-newer NVIDIA GPU with BF16 support (L4/A100 recommended). T4 is not suitable for this official BF16 implementation.
4. Select Runtime → Run all.
5. The notebook installs the model-card-tested package versions, downloads the model, runs a real OCR smoke test, then launches an authenticated Gradio GUI.
6. Upload multiple PDFs/images and download the ZIP.

## Exports
- Image-backed searchable PDF (invisible OCR text layer; approximate text positioning)
- Editable DOCX (text-first, not exact layout reconstruction)
- TXT and Markdown
- ZIP with output folders and CSV processing report

## Privacy and runtime
The Gradio share URL is temporary and protected by a generated password. Keep both private. Colab storage disappears when the runtime is reset; download output files before disconnecting.

## Model
https://huggingface.co/baidu/Unlimited-OCR
