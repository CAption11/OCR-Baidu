# Validation

Automated GitHub Actions tests cover:
- Compatible Gradio/Pillow dependency pins and successful imports of the runtime packages, including PyMuPDF (`fitz`).
- Notebook JSON validity and Python syntax for every code cell.
- Multi-page `infer_multi()` call with a mocked model, including preservation of input page order.
- Single-image `infer()` call with the official dynamic-tiling parameters.
- Rejection of missing/mismatched page markers instead of silently assigning merged text to pages.
- Searchable PDF text extraction for English, Devanagari and CJK using embedded Noto fonts.
- UI-to-batch parameter wiring for configurable pages per inference batch.

The notebook itself also runs:
- CUDA/BF16 GPU preflight.
- Searchable PDF, DOCX, TXT and Markdown exporter self-tests.
- A real Baidu model inference smoke test on a generated sample image before the GUI launches.

**Limit:** GitHub Actions cannot access a Colab GPU runtime or download/run the full Baidu model. Therefore, CI verifies the application logic and document outputs, while the final model inference smoke test must execute in Google Colab on an L4/A100-class BF16 GPU. No claim of successful live model inference is made until that test passes.
