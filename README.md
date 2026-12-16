# Unlimited OCR Workstation

Google Colab notebook for batch OCR using the official `baidu/Unlimited-OCR` model.

## Run
1. Open [Unlimited_OCR_Workstation.ipynb](Unlimited_OCR_Workstation.ipynb) in Google Colab.
2. Select Runtime → Change runtime type → GPU.
3. Choose an Ampere-or-newer NVIDIA GPU with BF16 support (L4/A100 recommended). The notebook metadata now requests L4; T4 is rejected by the model's BF16 preflight. Gradio 5.49.1 and Pillow 11.3.0 are pinned together to avoid the Gradio/Pillow dependency conflict, and the setup cell checks required imports.
4. Run all cells from top to bottom. The setup installs the compatible CUDA/PyTorch model stack, Gradio/Pillow GUI stack, document exporters and Noto Unicode fonts.
5. The notebook loads the official model, tests output generation, performs a real GPU OCR smoke test, then launches the authenticated Gradio GUI.
6. Upload multiple PDFs/images and download the ZIP.

## Processing
- Standalone images use Baidu `infer()` with dynamic tiling for higher-resolution page detail.
- PDF pages are sent to Baidu `infer_multi()` in configurable ordered batches (default 4 pages), preserving cross-page context within each batch.
- The page count returned by the model is checked before text is assigned to a page. Mismatched page markers fail the document rather than silently corrupting page order.
- Reduce pages per batch if GPU memory is limited.

## Exports
- Image-backed searchable PDF with invisible OCR text and Noto font support for common Unicode scripts, including Devanagari and CJK.
- Editable DOCX (text-first, not exact layout reconstruction)
- TXT and Markdown
- ZIP with output folders and CSV processing report

## Validation
GitHub Actions checks notebook JSON/Python syntax and runs functional tests for multi-page inference handling, page-order safety, Unicode searchable PDFs, and UI wiring. CI does not have the Colab GPU/model weights, so the real Baidu inference smoke test must run in Colab.

## Privacy and runtime
The Gradio share URL is temporary and protected by a generated password. Keep both private. Colab storage disappears when the runtime is reset; download output files before disconnecting.

## Model
https://huggingface.co/baidu/Unlimited-OCR
