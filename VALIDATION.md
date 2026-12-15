# Validation plan

The notebook includes:
- GPU capability preflight (requires CUDA and BF16)
- Output utility tests (searchable PDF text extraction, DOCX, TXT, Markdown)
- Real model smoke test using a generated synthetic image; the GUI launches only if inference returns non-empty text
- Multi-file queue and per-file failure isolation

The GitHub integration cannot execute a Colab GPU runtime. The model smoke test must complete in the user's Google Colab session before the program can be declared runtime-verified.
