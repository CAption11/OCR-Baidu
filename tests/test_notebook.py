import ast
import json
import re
import tempfile
import unicodedata
from pathlib import Path

import fitz
from PIL import Image
from docx import Document
from docx.shared import Inches, Pt


NOTEBOOK = Path("Unlimited_OCR_Workstation.ipynb")


def load_notebook():
    nb = json.loads(NOTEBOOK.read_text(encoding="utf-8"))
    assert nb["nbformat"] == 4
    return nb


def code_sources(nb):
    return [
        "".join(cell.get("source", []))
        for cell in nb["cells"]
        if cell.get("cell_type") == "code"
    ]


def extract_functions(source, names, namespace):
    tree = ast.parse(source)
    selected = [
        node for node in tree.body
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef))
        and node.name in names
    ]
    found = {node.name for node in selected}
    assert found == set(names), f"Missing functions: {set(names) - found}"
    module = ast.Module(body=selected, type_ignores=[])
    exec(compile(module, "<notebook-functions>", "exec"), namespace)
    return namespace


def test_notebook_json_and_all_python_cells_compile():
    nb = load_notebook()
    assert len(nb["cells"]) >= 15
    compiled = 0
    for i, cell in enumerate(nb["cells"]):
        if cell.get("cell_type") != "code":
            continue
        lines = []
        for line in "".join(cell.get("source", [])).splitlines():
            if line.lstrip().startswith(("%", "!")):
                continue
            lines.append(line)
        ast.parse("\n".join(lines), filename=f"cell-{i}")
        compiled += 1
    assert compiled >= 8


def test_multi_page_parser_and_model_call_order():
    nb = load_notebook()
    engine = next(s for s in code_sources(nb) if "def infer_image_batch" in s)
    ns = {"Path": Path, "tokenizer": object(), "ocr_model": None}
    extract_functions(engine, ["parse_model_pages", "infer_image_batch"], ns)

    assert ns["parse_model_pages"](("<PAGE>alpha<PAGE>beta", 7), 2) == ["alpha", "beta"]
    assert ns["parse_model_pages"]("<PAGE>one<PAGE>two", 2) == ["one", "two"]

    class FakeModel:
        def __init__(self):
            self.kwargs = None

        def infer_multi(self, *args, **kwargs):
            self.kwargs = kwargs
            return "<PAGE>first page<PAGE>second page", 14

    fake = FakeModel()
    ns["ocr_model"] = fake
    result = ns["infer_image_batch"](["p1.png", "p2.png"], Path(tempfile.mkdtemp()) / "out")
    assert result == ["first page", "second page"]
    assert fake.kwargs["image_files"] == ["p1.png", "p2.png"]
    assert fake.kwargs["save_results"] is True


def test_multi_page_parser_rejects_missing_page_markers():
    nb = load_notebook()
    engine = next(s for s in code_sources(nb) if "def infer_image_batch" in s)
    ns = {"Path": Path, "tokenizer": object()}
    extract_functions(engine, ["parse_model_pages", "infer_image_batch"], ns)

    class BadModel:
        def infer_multi(self, *args, **kwargs):
            return "one merged result without page markers", 5

    ns["ocr_model"] = BadModel()
    try:
        ns["infer_image_batch"](["p1.png", "p2.png"], Path(tempfile.mkdtemp()) / "out")
    except RuntimeError as exc:
        assert "for 2 input page(s)" in str(exc)
    else:
        raise AssertionError("Mismatched page count was not rejected")


def test_searchable_pdf_preserves_devanagari_and_cjk_text():
    nb = load_notebook()
    engine = next(s for s in code_sources(nb) if "def add_invisible_text" in s)
    ns = {"Path": Path, "fitz": fitz, "Image": Image}
    extract_functions(engine, ["add_invisible_text", "make_searchable_image_pdf"], ns)

    with tempfile.TemporaryDirectory() as tmp:
        image_path = Path(tmp) / "scan.png"
        pdf_path = Path(tmp) / "searchable.pdf"
        Image.new("RGB", (600, 300), "white").save(image_path)
        expected = "Invoice हिंदी 中文"
        ns["make_searchable_image_pdf"](image_path, expected, pdf_path, dpi=200)
        with fitz.open(pdf_path) as doc:
            extracted = doc[0].get_text()
        assert "Invoice" in extracted
        assert "हिंदी" in extracted, repr(extracted)
        assert "中文" in extracted, repr(extracted)


def test_ui_and_batch_signature_are_wired():
    nb = load_notebook()
    sources = code_sources(nb)
    batch_source = next(s for s in sources if "def run_batch(" in s)
    ui_source = next(s for s in sources if "GUI_USER" in s)
    assert "pages_per_batch" in batch_source
    assert "pages_per_batch" in ui_source
    assert "pages_per_batch]" in ui_source
    assert 'gpuType": "L4"' in NOTEBOOK.read_text(encoding="utf-8")

def test_single_image_uses_official_dynamic_tiling():
    nb = load_notebook()
    engine = next(s for s in code_sources(nb) if "def infer_one_image" in s)
    ns = {"Path": Path, "tokenizer": object(), "ocr_model": None}
    extract_functions(engine, ["parse_model_pages", "infer_one_image"], ns)

    class FakeModel:
        def __init__(self):
            self.kwargs = None

        def infer(self, *args, **kwargs):
            self.kwargs = kwargs
            return "single image text"

    fake = FakeModel()
    ns["ocr_model"] = fake
    result = ns["infer_one_image"]("scan.png", Path(tempfile.mkdtemp()) / "out")
    assert result == "single image text"
    assert fake.kwargs["image_file"] == "scan.png"
    assert fake.kwargs["crop_mode"] is True
    assert fake.kwargs["image_size"] == 640
    assert fake.kwargs["ngram_window"] == 128

def test_multi_page_searchable_pdf_keeps_page_order():
    nb = load_notebook()
    engine = next(s for s in code_sources(nb) if "def make_searchable_pdf" in s)
    ns = {"Path": Path, "fitz": fitz}
    extract_functions(engine, ["add_invisible_text", "make_searchable_pdf"], ns)

    with tempfile.TemporaryDirectory() as tmp:
        source_pdf = Path(tmp) / "source.pdf"
        output_pdf = Path(tmp) / "output.pdf"
        images = []
        source = fitz.open()
        source.new_page(width=300, height=400)
        source.new_page(width=300, height=400)
        source.save(source_pdf)
        source.close()
        for i in range(2):
            image_path = Path(tmp) / f"page_{i+1}.png"
            Image.new("RGB", (600, 800), "white").save(image_path)
            images.append(image_path)
        ns["make_searchable_pdf"](
            source_pdf, images, ["First page हिंदी", "Second page 中文"], output_pdf, 200
        )
        with fitz.open(output_pdf) as result:
            assert len(result) == 2
            assert "First page" in result[0].get_text()
            assert "हिंदी" in result[0].get_text()
            assert "Second page" in result[1].get_text()
            assert "中文" in result[1].get_text()


def test_docx_txt_and_markdown_exporters():
    nb = load_notebook()
    engine = next(s for s in code_sources(nb) if "def write_docx" in s)
    ns = {"Path": Path, "Document": Document, "Inches": Inches, "re": re}
    extract_functions(engine, ["write_docx", "write_text_files"], ns)

    with tempfile.TemporaryDirectory() as tmp:
        docx_path = Path(tmp) / "result.docx"
        txt_path = Path(tmp) / "result.txt"
        md_path = Path(tmp) / "result.md"
        ns["write_docx"](["First page", "Second page"], docx_path, "Test")
        ns["write_text_files"](["First page", "Second page"], txt_path, md_path, "Test")
        doc = Document(docx_path)
        paragraphs = "\\n".join(p.text for p in doc.paragraphs)
        assert "First page" in paragraphs and "Second page" in paragraphs
        assert "PAGE 1" in txt_path.read_text(encoding="utf-8")
        assert "## Page 2" in md_path.read_text(encoding="utf-8")

def test_install_pins_avoid_known_gradio_pillow_conflict():
    nb = load_notebook()
    install = next(s for s in code_sources(nb) if "Dependency import check: PASS" in s)
    assert '"Pillow==11.3.0"' in install
    assert '"gradio==5.49.1"' in install
    assert '"pymupdf==1.27.2.2"' in install
    assert '"cuda-python==12.9.4"' in install
    assert "importlib.import_module(module_name)" in install
    assert '"fitz"' in install and '"gradio"' in install


def test_runtime_dependencies_import_successfully():
    import gradio
    import PIL
    import fitz
    import transformers
    import matplotlib
    import einops
    import addict
    import easydict
    import psutil
    import docx
    import pandas

    assert fitz.__doc__ is not None
    assert gradio.__version__ == "5.49.1"
    assert PIL.__version__ == "11.3.0"
