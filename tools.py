"""容器交互工具、多模态工程图纸渲染切片与确定性交付物质量快检。

包含三项核心降本提分设计：
1. `collect_env_snapshot`：启动时 0 Token 确定性扫描容器文件、工程工具库与基线状态；
2. `inspect_visual`：PDF/Office 图纸渲染及归一化裁剪放大，按需注入多模态消息；
3. `check_deliverables`：零外部依赖快速扫描路径、Zip 层级、Excel 公式错误/未缓存值、Word/PDF/IFC 完整性。
"""

from __future__ import annotations

import base64
from io import BytesIO
import json
import os
import posixpath
import re
import shlex
from typing import Any

from PIL import Image

from config import HarnessConfig
from llm_client import clip
import taskbridge

IMAGE_EXTS = frozenset({".png", ".jpg", ".jpeg", ".webp", ".gif"})
DOC_VISUAL_EXTS = frozenset({".pdf", ".docx", ".xlsx", ".pptx"})
BINARY_EXTS = IMAGE_EXTS | DOC_VISUAL_EXTS | frozenset({
    ".zip", ".tar", ".gz", ".7z", ".dwg", ".dxf", ".ifc", ".rvt", ".step", ".stp"
})
MAX_DELIVERABLE_BYTES = 95 * 1024 * 1024

_DELIVERABLE_EXT_PATTERN = r"zip|xlsx|docx|pdf|ifc|py|md|dxf|csv|json|txt"
_CANDIDATE_DELIVERABLE_RE = re.compile(
    rf"(/(?:app|filesystem)/[A-Za-z0-9_./-]+\.(?:{_DELIVERABLE_EXT_PATTERN}))"
    r"(?![A-Za-z0-9_-]|\.[A-Za-z0-9_-])",
    re.I,
)
_DELIVERABLE_ACTION_RE = re.compile(
    r"\b(?:write|save|deliver(?:able)?s?|output|create|place|export|submit|produce)\b",
    re.I,
)
_SENTENCE_SPLIT_RE = re.compile(r"[\n;!?]|\.\s")
_EXCLUDED_INPUT_MARKERS = ("/library/", "/templates/")


def extract_expected_deliverables(instruction: str) -> list[str]:
  """从任务提示词中提取声明的交付物绝对路径，用于零成本缺失门控。

  仅提取同句前 80 字符内出现交付动作词且位于 `/app/` 或 `/filesystem/` 下的路径，
  自动排除 `task.md` 及 `/library/`、`/templates/` 等只读输入路径并保持顺序去重。
  """
  found: list[str] = []
  for match in _CANDIDATE_DELIVERABLE_RE.finditer(instruction or ""):
    path = match.group(1)
    if path.endswith("/task.md") or any(
        marker in path for marker in _EXCLUDED_INPUT_MARKERS
    ):
      continue
    prefix_raw = (instruction or "")[max(0, match.start() - 160) : match.start()]
    same_clause = _SENTENCE_SPLIT_RE.split(prefix_raw)[-1]
    if _DELIVERABLE_ACTION_RE.search(same_clause[-80:]):
      if path not in found:
        found.append(path)
  return found

# 在容器内通过 python3 标准库直接运行的环境勘察脚本（0 LLM Token）
ENV_SNAPSHOT_SCRIPT = r"""
import importlib.util, json, os, shutil

roots = []
for p in [os.getcwd(), "/app", "/filesystem"]:
    ap = os.path.abspath(p)
    if os.path.isdir(ap) and ap not in roots:
        roots.append(ap)

files = {}
skip_dirs = {".git", "__pycache__", "node_modules", ".venv", "venv"}
for root in roots:
    for cur, dirs, names in os.walk(root):
        dirs[:] = sorted(d for d in dirs if d not in skip_dirs and not d.startswith(".ple_"))
        for name in sorted(names):
            if name.startswith(".ple_"):
                continue
            fp = os.path.join(cur, name)
            try:
                st = os.lstat(fp)
                files[fp] = {"size": st.st_size, "mtime_ns": st.st_mtime_ns}
            except OSError:
                pass
            if len(files) >= 240:
                break
        if len(files) >= 240:
            break

cmds = {c: bool(shutil.which(c)) for c in (
    "python3", "pdftoppm", "soffice", "libreoffice", "gmsh", "ccx", "ngspice"
)}
pkgs = {p: (importlib.util.find_spec(p) is not None) for p in (
    "numpy", "scipy", "pandas", "openpyxl", "docx", "pypdf",
    "pypdfium2", "fitz", "ifcopenshell", "matplotlib", "ezdxf", "PIL"
)}
print(json.dumps({"roots": roots, "files": files, "cmds": cmds, "pkgs": pkgs}))
"""

# 在容器内通过 python3 标准库渲染 PDF/Office 页面的脚本（不依赖特定第三方库）
RENDER_PAGE_SCRIPT = r"""
import glob, json, os, shutil, subprocess, sys

src, outdir, page, dpi = sys.argv[1], sys.argv[2], int(sys.argv[3]), int(sys.argv[4])
os.makedirs(outdir, exist_ok=True)
ext = os.path.splitext(src)[1].lower()
pdf_path = src

if ext in (".docx", ".xlsx", ".pptx"):
    office = shutil.which("soffice") or shutil.which("libreoffice")
    if not office:
        print(json.dumps({"ok": False, "error": "soffice/libreoffice not installed in container"}))
        sys.exit(0)
    proc = subprocess.run(
        [office, "--headless", "--convert-to", "pdf", "--outdir", outdir, src],
        capture_output=True, text=True, timeout=120
    )
    pdfs = sorted(glob.glob(os.path.join(outdir, "*.pdf")))
    if proc.returncode != 0 or not pdfs:
        print(json.dumps({"ok": False, "error": f"office->pdf failed: {proc.stderr[-300:]}"}))
        sys.exit(0)
    pdf_path = pdfs[0]

out_png = os.path.join(outdir, "rendered.png")
total_pages = None

if shutil.which("pdftoppm"):
    if shutil.which("pdfinfo"):
        info = subprocess.run(["pdfinfo", pdf_path], capture_output=True, text=True)
        for line in info.stdout.splitlines():
            if line.startswith("Pages:"):
                try:
                    total_pages = int(line.split(":", 1)[1].strip())
                except ValueError:
                    pass
    prefix = os.path.join(outdir, "page")
    proc = subprocess.run(
        ["pdftoppm", "-png", "-r", str(dpi), "-f", str(page), "-l", str(page), "-singlefile", pdf_path, prefix],
        capture_output=True, text=True, timeout=120
    )
    if proc.returncode == 0 and os.path.isfile(prefix + ".png"):
        os.replace(prefix + ".png", out_png)
        print(json.dumps({"ok": True, "png": out_png, "total_pages": total_pages}))
        sys.exit(0)

try:
    import pypdfium2 as pdfium
    doc = pdfium.PdfDocument(pdf_path)
    total_pages = len(doc)
    idx = max(0, min(page - 1, total_pages - 1))
    bmp = doc[idx].render(scale=dpi / 72.0)
    bmp.to_pil().save(out_png)
    print(json.dumps({"ok": True, "png": out_png, "total_pages": total_pages}))
    sys.exit(0)
except Exception:
    pass

try:
    import fitz
    doc = fitz.open(pdf_path)
    total_pages = len(doc)
    idx = max(0, min(page - 1, total_pages - 1))
    pix = doc[idx].get_pixmap(dpi=dpi)
    pix.save(out_png)
    print(json.dumps({"ok": True, "png": out_png, "total_pages": total_pages}))
    sys.exit(0)
except Exception as exc:
    print(json.dumps({"ok": False, "error": f"no working PDF renderer (pdftoppm/pypdfium2/fitz): {exc}"}))
"""

# 在容器内通过 python3 标准库执行的交付物静态与内容体检脚本
DELIVERABLE_AUDIT_SCRIPT = r"""
import ast, io, json, os, re, sys, zipfile
import xml.etree.ElementTree as ET

MAX_BYTES = 95 * 1024 * 1024
ERR_TOKENS = {"#REF!", "#DIV/0!", "#VALUE!", "#NAME?", "#N/A", "#NUM!", "#NULL!"}
BAD_NUM_STRS = {"nan", "inf", "-inf", "infinity", "-infinity"}
BAD_TEXT_NUM_RE = re.compile(r"(?<![A-Za-z0-9_])(?:NaN|-?Infinity)(?![A-Za-z0-9_])")
PLACEHOLDER_RE = re.compile(r"(?<![A-Za-z0-9_])(?:TODO|TBD|PLACEHOLDER)(?![A-Za-z0-9_])")

def _reject_json_const(constant):
    raise ValueError(f"invalid JSON numeric constant: {constant}")

def audit_xlsx_stream(zf_or_path, label):
    errors, warns, notes = [], [], []
    try:
        zf = zipfile.ZipFile(zf_or_path, "r") if isinstance(zf_or_path, str) else zf_or_path
        names = set(zf.namelist())
        sheets = sorted(n for n in names if n.startswith("xl/worksheets/") and n.endswith(".xml"))
        if not sheets:
            errors.append(f"{label}: missing xl/worksheets/*.xml")
            return errors, warns, notes
        shared_strings = []
        if "xl/sharedStrings.xml" in names:
            ss_root = ET.fromstring(zf.read("xl/sharedStrings.xml"))
            for si in ss_root:
                if si.tag.split("}")[-1] == "si":
                    shared_strings.append(
                        "".join(t.text or "" for t in si.iter() if t.tag.split("}")[-1] == "t").strip()
                    )
        err_cells, bad_nums, formula_total, formula_uncached = [], [], 0, 0
        for sname in sheets:
            root = ET.fromstring(zf.read(sname))
            for elem in root.iter():
                if not elem.tag.endswith("}c") and elem.tag != "c":
                    continue
                ref = elem.attrib.get("r", "?")
                ctype = elem.attrib.get("t", "")
                f_node, v_node, is_node = None, None, None
                for ch in elem:
                    t = ch.tag.split("}")[-1]
                    if t == "f":
                        f_node = ch
                    elif t == "v":
                        v_node = ch
                    elif t == "is":
                        is_node = ch
                val = (v_node.text or "").strip() if v_node is not None and v_node.text else ""
                cell_text = val
                if is_node is not None:
                    cell_text = "".join(t.text or "" for t in is_node.iter() if t.tag.split("}")[-1] == "t").strip()
                elif ctype == "s" and val.isdigit():
                    idx = int(val)
                    if 0 <= idx < len(shared_strings):
                        cell_text = shared_strings[idx]
                if ctype == "e" or cell_text in ERR_TOKENS:
                    err_cells.append(f"{os.path.basename(sname)}!{ref}={cell_text or 'ERR'}")
                elif cell_text and cell_text.lower() in BAD_NUM_STRS:
                    bad_nums.append(f"{os.path.basename(sname)}!{ref}={cell_text}")
                if f_node is not None:
                    formula_total += 1
                    if not val and not cell_text:
                        formula_uncached += 1
        if err_cells:
            errors.append(f"{label}: formula errors {err_cells[:10]}")
        if bad_nums:
            errors.append(f"{label}: NaN/Infinity values {bad_nums[:10]}")
        if formula_uncached > 0:
            errors.append(f"{label}: {formula_uncached}/{formula_total} formula cells lack cached <v> values (run soffice --headless --convert-to xlsx)")
        notes.append(f"{label}: {len(sheets)} sheets, {formula_total} formulas")
    except Exception as exc:
        errors.append(f"{label}: invalid xlsx ({exc})")
    return errors, warns, notes

def audit_docx_stream(zf_or_path, label):
    errors, warns, notes = [], [], []
    try:
        zf = zipfile.ZipFile(zf_or_path, "r") if isinstance(zf_or_path, str) else zf_or_path
        if "word/document.xml" not in zf.namelist():
            errors.append(f"{label}: missing word/document.xml")
            return errors, warns, notes
        root = ET.fromstring(zf.read("word/document.xml"))
        paras = sum(1 for e in root.iter() if e.tag.split("}")[-1] == "p")
        tables = sum(1 for e in root.iter() if e.tag.split("}")[-1] == "tbl")
        texts = [e.text or "" for e in root.iter() if e.tag.split("}")[-1] == "t"]
        full_text = "\n".join(texts)
        chars = sum(len(t) for t in texts)
        if chars == 0 and tables == 0:
            errors.append(f"{label}: docx has 0 characters and 0 tables")
        if PLACEHOLDER_RE.search(full_text):
            warns.append(f"{label}: contains unresolved TODO/TBD/PLACEHOLDER markers")
        notes.append(f"{label}: {paras} paragraphs, {tables} tables, {chars} chars")
    except Exception as exc:
        errors.append(f"{label}: invalid docx ({exc})")
    return errors, warns, notes

def audit_pdf_bytes(raw, label):
    errors, warns, notes = [], [], []
    if not raw:
        return [f"{label}: empty (0 bytes)"], warns, notes
    if not raw.startswith(b"%PDF-"):
        errors.append(f"{label}: missing %PDF- header")
    pages = len(re.findall(rb"/Type\s*/Page\b", raw))
    notes.append(f"{label}: pdf ({len(raw)} bytes), ~{pages} page objects")
    return errors, warns, notes

def audit_text_bytes(raw, label, ext):
    errors, warns, notes = [], [], []
    if not raw:
        return [f"{label}: empty (0 bytes)"], warns, notes
    text = raw.decode("utf-8", "replace")
    lines = text.splitlines()
    if ext == ".py":
        try:
            ast.parse(text, filename=label)
        except SyntaxError as exc:
            errors.append(f"{label}: Python SyntaxError at line {exc.lineno}: {exc.msg}")
        notes.append(f"{label}: py ({len(raw)} bytes, {len(lines)} lines)")
    elif ext == ".json":
        try:
            json.loads(text, parse_constant=_reject_json_const)
        except ValueError as exc:
            errors.append(f"{label}: invalid JSON ({exc})")
        notes.append(f"{label}: json ({len(raw)} bytes)")
    elif ext == ".dxf":
        if not any(ln.strip() == "EOF" for ln in lines[-8:]):
            errors.append(f"{label}: truncated/invalid dxf (missing trailing EOF)")
        notes.append(f"{label}: dxf ({len(raw)} bytes, {len(lines)} lines)")
    elif ext == ".csv":
        if BAD_TEXT_NUM_RE.search(text):
            errors.append(f"{label}: contains NaN/Infinity literal")
        if PLACEHOLDER_RE.search(text):
            warns.append(f"{label}: contains unresolved TODO/TBD/PLACEHOLDER markers")
        notes.append(f"{label}: csv ({len(raw)} bytes, {len(lines)} lines)")
    else:
        if PLACEHOLDER_RE.search(text):
            warns.append(f"{label}: contains unresolved TODO/TBD/PLACEHOLDER markers")
        notes.append(f"{label}: text ({len(raw)} bytes, {len(lines)} lines)")
    return errors, warns, notes

def audit_path(path):
    errors, warns, notes = [], [], []
    if os.path.islink(path):
        warns.append(f"{path}: is a symlink (graders expect regular files)")
    if not os.path.exists(path):
        return [f"{path}: file does not exist"], warns, notes
    if os.path.isdir(path):
        items = sum(len(fs) for _, _, fs in os.walk(path))
        notes.append(f"{path}: directory with {items} files")
        return errors, warns, notes
    size = os.path.getsize(path)
    if size == 0:
        errors.append(f"{path}: empty (0 bytes)")
        return errors, warns, notes
    if size > MAX_BYTES:
        errors.append(f"{path}: {size} bytes exceeds 95 MiB limit")
    ext = os.path.splitext(path)[1].lower()
    if ext == ".zip":
        try:
            with zipfile.ZipFile(path, "r") as zf:
                bad = zf.testzip()
                if bad:
                    errors.append(f"{path}: corrupt zip member {bad}")
                names = zf.namelist()
                notes.append(f"{path}: zip ({size} bytes), {len(names)} entries, sample={names[:20]}")
                for member in names:
                    if member.endswith("/"):
                        continue
                    mext = os.path.splitext(member)[1].lower()
                    mlabel = f"{path}!{member}"
                    if mext in (".xlsx", ".docx"):
                        buf = io.BytesIO(zf.read(member))
                        fn = audit_xlsx_stream if mext == ".xlsx" else audit_docx_stream
                        with zipfile.ZipFile(buf, "r") as inner_zf:
                            e2, w2, n2 = fn(inner_zf, mlabel)
                            errors.extend(e2); warns.extend(w2); notes.extend(n2)
                    elif mext == ".pdf":
                        e2, w2, n2 = audit_pdf_bytes(zf.read(member), mlabel)
                        errors.extend(e2); warns.extend(w2); notes.extend(n2)
                    elif mext in (".py", ".json", ".csv", ".dxf", ".md", ".txt"):
                        e2, w2, n2 = audit_text_bytes(zf.read(member), mlabel, mext)
                        errors.extend(e2); warns.extend(w2); notes.extend(n2)
        except Exception as exc:
            errors.append(f"{path}: invalid zip ({exc})")
    elif ext == ".xlsx":
        e2, w2, n2 = audit_xlsx_stream(path, path)
        errors.extend(e2); warns.extend(w2); notes.extend(n2)
    elif ext == ".docx":
        e2, w2, n2 = audit_docx_stream(path, path)
        errors.extend(e2); warns.extend(w2); notes.extend(n2)
    elif ext == ".pdf":
        with open(path, "rb") as f:
            e2, w2, n2 = audit_pdf_bytes(f.read(), path)
        errors.extend(e2); warns.extend(w2); notes.extend(n2)
    elif ext in (".py", ".json", ".csv", ".dxf", ".md", ".txt"):
        with open(path, "rb") as f:
            e2, w2, n2 = audit_text_bytes(f.read(), path, ext)
        errors.extend(e2); warns.extend(w2); notes.extend(n2)
    elif ext == ".ifc":
        with open(path, "rb") as f:
            raw = f.read()
        txt_head = raw[:4096].decode("utf-8", "replace")
        if "ISO-10303-21;" not in txt_head:
            errors.append(f"{path}: missing ISO-10303-21; STEP header")
        entities = len(re.findall(rb"^#\d+=", raw, re.M))
        notes.append(f"{path}: ifc ({size} bytes), {entities} entities")
        unit_scale = None
        try:
            import ifcopenshell
            model = ifcopenshell.open(path)
            notes.append(f"{path}: ifcopenshell parsed schema={model.schema}")
            try:
                import ifcopenshell.util.unit as _ifc_unit
                unit_scale = float(_ifc_unit.calculate_unit_scale(model))
            except Exception:
                unit_scale = None
            try:
                import ifcopenshell.validate as _ifc_val
                jl = _ifc_val.json_logger()
                _ifc_val.validate(model, jl, express_rules=True)
                v_errs = [
                    s for s in getattr(jl, "statements", [])
                    if not (isinstance(s, dict) and str(s.get("level", "error")).lower() == "warning")
                ]
                notes.append(f"{path}: ifcopenshell.validate express_rules={len(v_errs)} error(s)")
                for s in v_errs[:6]:
                    if isinstance(s, dict):
                        attr = s.get("attribute") or s.get("type") or "schema"
                        msg = str(s.get("message") or "").splitlines()[0][:180]
                    else:
                        attr, msg = "schema", str(s).splitlines()[0][:180]
                    errors.append(f"{path}: IFC EXPRESS violation ({attr}): {msg}")
            except ImportError:
                pass
            except Exception as exc:
                warns.append(f"{path}: ifcopenshell.validate skipped ({exc})")
        except ImportError:
            pass
        except Exception as exc:
            errors.append(f"{path}: ifcopenshell failed ({exc})")
        raw_txt = raw.decode("utf-8", "replace")
        if unit_scale is None:
            m_si = re.search(r"IFCSIUNIT\s*\([^)]*\.LENGTHUNIT\.[^)]*\)", raw_txt, re.I)
            if m_si:
                u_clause = m_si.group(0).upper()
                if ".MILLI." in u_clause:
                    unit_scale = 0.001
                elif ".CENTI." in u_clause:
                    unit_scale = 0.01
                elif ".MICRO." in u_clause:
                    unit_scale = 1e-6
                elif ".KILO." in u_clause:
                    unit_scale = 1000.0
                else:
                    unit_scale = 1.0
            else:
                unit_scale = 0.3048 if re.search(r"IFCCONVERSIONBASEDUNIT\s*\([^)]*FEET|FOOT", raw_txt, re.I) else 1.0
        xs, ys, zs = [], [], []
        for pm in re.finditer(r"IFCCARTESIANPOINT\s*\(\s*\(\s*([^)]+)\s*\)\s*\)", raw_txt, re.I):
            parts = [p.strip() for p in pm.group(1).split(",") if p.strip()]
            if len(parts) < 3:
                continue
            try:
                x, y, z = float(parts[0]), float(parts[1]), float(parts[2])
            except ValueError:
                continue
            xs.append(x); ys.append(y); zs.append(z)
        if xs and ys:
            dx_m = (max(xs) - min(xs)) * unit_scale
            dy_m = (max(ys) - min(ys)) * unit_scale
            dz_m = (max(zs) - min(zs)) * unit_scale
            notes.append(f"{path}: ifc unit_scale={unit_scale}m/unit, span_m=({dx_m:.2f}, {dy_m:.2f}, {dz_m:.2f})")
            if 0 < max(dx_m, dy_m) < 2.0 or max(dx_m, dy_m) > 20000.0:
                errors.append(
                    f"{path}: suspicious physical IFC extent ({dx_m:.3f}m x {dy_m:.3f}m) with unit_scale={unit_scale}m/unit (likely 1000x m vs mm unit mismatch)"
                )
    else:
        notes.append(f"{path}: regular file ({size} bytes)")
    return errors, warns, notes

paths = json.loads(sys.argv[1])
all_errors, all_warns, all_notes = [], [], []
for p in paths:
    e, w, n = audit_path(p)
    all_errors.extend(e); all_warns.extend(w); all_notes.extend(n)
print(json.dumps({"errors": all_errors, "warnings": all_warns, "notes": all_notes}))
"""

DISCOVER_MODIFIED_SCRIPT = r"""
import json, os, sys

baseline = json.loads(sys.argv[1])
roots = json.loads(sys.argv[2])
skip_dirs = {".git", "__pycache__", "node_modules", ".venv", "venv"}
changed = []
for root in roots:
    if not os.path.isdir(root):
        continue
    for cur, dirs, names in os.walk(root):
        dirs[:] = sorted(d for d in dirs if d not in skip_dirs and not d.startswith(".ple_"))
        for name in sorted(names):
            if name.startswith(".ple_"):
                continue
            fp = os.path.join(cur, name)
            try:
                st = os.lstat(fp)
            except OSError:
                continue
            prev = baseline.get(fp)
            if prev is None or st.st_size != prev.get("size") or st.st_mtime_ns != prev.get("mtime_ns"):
                changed.append(fp)
print(json.dumps(changed[:40]))
"""


def make_tool(
    name: str, description: str, required: list[str], **properties: Any
) -> dict[str, Any]:
  """构造标准的 OpenAI Function Calling 工具定义字典。"""
  return {
      "type": "function",
      "function": {
          "name": name,
          "description": description,
          "parameters": {
              "type": "object",
              "properties": properties,
              "required": required,
          },
      },
  }


def unique_name(name: str, taken: Any) -> str:
  """将工具名截断至 64 字符内，重名时自动追加 `_2`、`_3` 等后缀。"""
  candidate, n = name[:64], 1
  while candidate in taken:
    n += 1
    candidate = f"{name[:63 - len(str(n))]}_{n}"
  return candidate


def prepare_image_data_uri(
    raw_bytes: bytes,
    *,
    crop: list[float] | None = None,
    max_side: int = 1280,
    max_bytes: int = 4 * 1024 * 1024,
) -> tuple[str, int, int]:
  """利用 Pillow 对图片执行可选归一化裁剪、等比缩放与体积控制，返回 data URI。

  Args:
    raw_bytes: 原始图片二进制内容。
    crop: 可选归一化矩形 `[x0, y0, x1, y1]`（范围 `0.0~1.0`）。
    max_side: 长边最大像素限制。
    max_bytes: 输出字节数上限，超出时自动转为压缩 JPEG。

  Returns:
    `(data_uri, width, height)` 三元组。

  Raises:
    ValueError: 当 `crop` 参数非法或图片无法解码时抛出。
  """
  with Image.open(BytesIO(raw_bytes)) as img:
    if img.mode not in ("RGB", "L"):
      bg = Image.new("RGB", img.size, (255, 255, 255))
      if img.mode in ("RGBA", "LA") or "transparency" in img.info:
        rgba = img.convert("RGBA")
        bg.paste(rgba, mask=rgba.split()[-1])
      else:
        bg.paste(img.convert("RGB"))
      work = bg
    else:
      work = img.convert("RGB")

    w, h = work.size
    if crop is not None:
      if (
          not isinstance(crop, list)
          or len(crop) != 4
          or not all(isinstance(v, (int, float)) for v in crop)
      ):
        raise ValueError("crop must be a list of 4 numbers [x0, y0, x1, y1]")
      x0, y0, x1, y1 = (float(v) for v in crop)
      if not (0.0 <= x0 < x1 <= 1.0 and 0.0 <= y0 < y1 <= 1.0):
        raise ValueError("crop values must satisfy 0.0 <= x0 < x1 <= 1.0 and 0.0 <= y0 < y1 <= 1.0")
      box = (
          max(0, min(w - 1, int(round(x0 * w)))),
          max(0, min(h - 1, int(round(y0 * h)))),
          max(1, min(w, int(round(x1 * w)))),
          max(1, min(h, int(round(y1 * h)))),
      )
      if box[2] <= box[0] or box[3] <= box[1]:
        raise ValueError("crop box has zero area")
      work = work.crop(box)
      w, h = work.size

    if max(w, h) > max_side:
      scale = max_side / float(max(w, h))
      work = work.resize(
          (max(1, int(round(w * scale))), max(1, int(round(h * scale)))),
          Image.Resampling.LANCZOS,
      )
      w, h = work.size

    out = BytesIO()
    work.save(out, format="PNG", optimize=True)
    payload = out.getvalue()
    mime = "image/png"
    if len(payload) > max_bytes:
      for q in (85, 70, 55):
        out = BytesIO()
        work.save(out, format="JPEG", quality=q, optimize=True)
        payload = out.getvalue()
        mime = "image/jpeg"
        if len(payload) <= max_bytes:
          break

  b64 = base64.b64encode(payload).decode("ascii")
  return f"data:{mime};base64,{b64}", w, h


class MCPServer(taskbridge.MCPClient):
  """单个任务 MCP 服务器的客户端封装。"""

  def __init__(self, session: taskbridge.Session, spec: dict[str, Any]):
    super().__init__(session, spec["url"], client="ple-eor-harness")
    self.name = spec["name"]
    self.tools: list[dict[str, Any]] = []

  async def start(self) -> None:
    """完成 MCP 初始化握手并拉取工具列表。"""
    await self.initialize()
    self.tools = await self.list_tools()

  async def call(
      self, name: str, arguments: dict[str, Any], max_chars: int
  ) -> str:
    """调用远端 MCP 工具并将返回值规整为文本输出。"""
    result = await self.call_tool(name, arguments)
    parts: list[str] = []
    content = (
        result.get("content") if isinstance(result.get("content"), list) else []
    )
    for item in content:
      kind = item.get("type") if isinstance(item, dict) else None
      if kind == "text":
        parts.append(str(item.get("text", "")))
      elif kind == "resource":
        parts.append(json.dumps(item.get("resource"))[:max_chars])
      elif kind == "resource_link":
        parts.append(json.dumps(item)[:max_chars])
      else:
        parts.append(f"[{kind or 'unknown'} content not shown]")
    if not parts and result.get("structuredContent") is not None:
      parts.append(json.dumps(result["structuredContent"]))
    text = "\n".join(parts) or "(no content)"
    return f"error: {text}" if result.get("isError") else text


BASE_READONLY_TOOLS = [
    make_tool(
        "bash",
        "Run a bash command in the task container and return exit code and"
        " output. Each call starts a new subshell in workdir; only files"
        " persist.",
        ["command"],
        command={"type": "string"},
        timeout_sec={
            "type": "integer",
            "description": "Timeout seconds (default 120, max 600).",
        },
    ),
    make_tool(
        "read_file",
        "Read a UTF-8 text file from the task container (supports line paging"
        " with 1-based offset and limit).",
        ["path"],
        path={"type": "string"},
        offset={
            "type": "integer",
            "description": "Optional 1-based start line number.",
        },
        limit={
            "type": "integer",
            "description": "Optional max lines to return.",
        },
    ),
    make_tool(
        "inspect_visual",
        "Render a drawing/document page (.pdf/.docx/.xlsx/.pptx) or read an"
        " image (.png/.jpg/.webp) to inspect visually. Supports normalized crop"
        " [x0,y0,x1,y1] in 0..1 to zoom into blueprint details.",
        ["path"],
        path={"type": "string"},
        page={
            "type": "integer",
            "description": "1-based page number for PDF/Office files (default 1).",
        },
        crop={
            "type": "array",
            "items": {"type": "number"},
            "description": "Optional normalized [x0, y0, x1, y1] box in 0..1.",
        },
        dpi={
            "type": "integer",
            "description": "Render DPI (optional; higher for dense CAD text).",
        },
    ),
    make_tool(
        "check_deliverables",
        "Verify deliverable files on disk: existence, non-empty size, zip"
        " layout, Excel formula errors/uncached values, Word/PDF/IFC integrity."
        " Omit paths to check all modified/touched files.",
        [],
        paths={
            "type": "array",
            "items": {"type": "string"},
            "description": "Optional container file paths to inspect.",
        },
    ),
]

WRITE_EDIT_TOOLS = [
    make_tool(
        "write_file",
        "Create or overwrite a text file in the task container; parent"
        " directories are created automatically.",
        ["path", "content"],
        path={"type": "string"},
        content={"type": "string"},
        append={
            "type": "boolean",
            "description": "Append to existing file instead of overwriting.",
        },
    ),
    make_tool(
        "edit_file",
        "Replace exact text in a UTF-8 file. old_text must match uniquely"
        " unless replace_all is true.",
        ["path", "old_text", "new_text"],
        path={"type": "string"},
        old_text={"type": "string"},
        new_text={"type": "string"},
        replace_all={"type": "boolean"},
    ),
]

MCP_TOOLS = [
    make_tool(
        "mcp_find",
        "Search task MCP tools by keyword and return matching schemas.",
        ["query"],
        query={"type": "string"},
    ),
    make_tool(
        "mcp_call",
        "Invoke one of the task MCP tools listed by name.",
        ["tool", "arguments"],
        tool={"type": "string"},
        arguments={"type": "object"},
    ),
]


class ToolRegistry:
  """管理容器内文件/命令/视觉/质检与 MCP 工具的统一分发器。"""

  def __init__(self, session: taskbridge.Session, cfg: HarnessConfig) -> None:
    self.session = session
    self.cfg = cfg
    self.mcp: dict[str, tuple[MCPServer, dict[str, Any]]] = {}
    self.mcp_tools: list[dict[str, Any]] = []
    self.pending_visuals: list[tuple[str, str]] = []
    self.touched_paths: list[str] = []
    self.baseline_files: dict[str, dict[str, int]] = {}
    self.snapshot_roots: list[str] = [session.workdir]
    self.expected_deliverables: list[str] = extract_expected_deliverables(
        session.instruction
    )

  def full_tools(self) -> list[dict[str, Any]]:
    """返回求解/修复阶段可用的全量工具定义列表。"""
    return list(BASE_READONLY_TOOLS) + list(WRITE_EDIT_TOOLS) + self.mcp_tools

  def readonly_tools(self) -> list[dict[str, Any]]:
    """返回独立审查阶段可用的只读工具定义列表。"""
    return list(BASE_READONLY_TOOLS) + self.mcp_tools

  def path(self, path: str) -> str:
    """将相对路径解析为基于 `workdir` 的容器绝对路径。"""
    return (
        path
        if path.startswith("/")
        else posixpath.join(self.session.workdir, path)
    )

  def _record_touch(self, resolved: str) -> None:
    """记录 Harness 写入或修改过的交付候选路径。"""
    if not resolved.startswith("/tmp/.ple_") and resolved not in self.touched_paths:
      self.touched_paths.append(resolved)

  async def connect_mcp(self) -> str:
    """连接任务容器内的所有 MCP 服务并生成系统提示词描述。"""
    from prompts import MCP_CATALOG_NOTE, MCP_DIRECT_NOTE  # 避免循环导入

    for spec in self.session.mcp_servers:
      server = MCPServer(self.session, spec)
      try:
        await server.start()
      except (taskbridge.TaskError, RuntimeError, ValueError) as exc:
        await self.session.log(f"MCP server {server.name} unavailable: {exc}")
        continue
      for t in server.tools:
        name = re.sub(r"[^A-Za-z0-9_-]", "_", f"{server.name}__{t['name']}")
        self.mcp[unique_name(name, self.mcp)] = (server, t)
      await self.session.log(
          f"MCP server {server.name}: {len(server.tools)} tools"
      )
    if not self.mcp:
      return ""
    functions = [
        {
            "type": "function",
            "function": {
                "name": name,
                "description": (t.get("description") or t["name"])[:1024],
                "parameters": (
                    {
                        k: v
                        for k, v in (t.get("inputSchema") or {}).items()
                        if k != "$schema"
                    }
                    or {"type": "object", "properties": {}}
                ),
            },
        }
        for name, (_, t) in self.mcp.items()
    ]
    base_count = len(BASE_READONLY_TOOLS) + len(WRITE_EDIT_TOOLS)
    if (
        len(json.dumps(functions)) <= self.cfg.direct_mcp_chars
        and base_count + len(functions) <= self.cfg.max_tools
    ):
      self.mcp_tools = functions
      return MCP_DIRECT_NOTE
    self.mcp_tools = list(MCP_TOOLS)
    servers: dict[str, list[str]] = {}
    for name, (server, _) in self.mcp.items():
      servers.setdefault(server.name, []).append(name)
    catalog = "\n".join(
        f"- {srv}: {', '.join(names)}" for srv, names in servers.items()
    )
    return MCP_CATALOG_NOTE.format(catalog=catalog)

  async def collect_env_snapshot(self) -> str:
    """在首轮 LLM 调用前零 Token 扫描容器目录结构、工具库与文件基线。"""
    cmd = f"python3 -c {shlex.quote(ENV_SNAPSHOT_SCRIPT)}"
    try:
      res = await self.session.exec(cmd, timeout_sec=30)
    except taskbridge.TaskError:
      return ""
    if res.get("exit_code") != 0:
      out = (res.get("output") or "").strip()[:1500]
      return f"<environment_snapshot>\nworkdir: {self.session.workdir}\nnote: {out}\n</environment_snapshot>"
    try:
      data = json.loads((res.get("output") or "").strip())
    except ValueError:
      return ""
    self.snapshot_roots = data.get("roots") or [self.session.workdir]
    files = data.get("files") or {}
    self.baseline_files = files
    cmds = [k for k, v in (data.get("cmds") or {}).items() if v]
    pkgs = [k for k, v in (data.get("pkgs") or {}).items() if v]
    lines = [
        "<environment_snapshot>",
        f"workdir: {self.session.workdir}",
        f"available_cli: {', '.join(cmds) or 'python3'}",
        f"python_pkgs: {', '.join(pkgs) or 'stdlib only'}",
        f"files_found ({len(files)}):",
    ]
    for fp, meta in list(files.items())[:80]:
      lines.append(f"  {fp} ({meta.get('size', 0)} B)")
    if len(files) > 80:
      lines.append(f"  ... ({len(files) - 80} more files)")
    lines.append("</environment_snapshot>")
    return "\n".join(lines)

  async def run_tool(self, name: str, args: dict[str, Any]) -> str:
    """按名称调度执行单个工具并返回裁剪后的文本结果。"""
    await self.session.log(f"{name} {json.dumps(args, ensure_ascii=False)[:400]}")
    try:
      if name == "mcp_call":
        target, call_args = str(args.get("tool", "")), args.get("arguments") or {}
        if isinstance(call_args, str):
          call_args = json.loads(call_args)
        if target not in self.mcp:
          return f"error: no MCP tool named {target!r}; call mcp_find first"
        server, tool_spec = self.mcp[target]
        return clip(
            await server.call(
                tool_spec["name"], call_args, self.cfg.tool_result_chars
            ),
            self.cfg.tool_result_chars,
        )
      if name in self.mcp:
        server, tool_spec = self.mcp[name]
        return clip(
            await server.call(
                tool_spec["name"], args, self.cfg.tool_result_chars
            ),
            self.cfg.tool_result_chars,
        )
      if name == "mcp_find":
        return self.find_mcp(str(args.get("query", "")))

      handlers = {
          "bash": self.bash,
          "read_file": self.read_file,
          "write_file": self.write_file,
          "edit_file": self.edit_file,
          "inspect_visual": self.inspect_visual,
          "check_deliverables": self.check_deliverables,
      }
      handler = handlers.get(name)
      if handler is None:
        return f"error: unknown tool {name}"
      return clip(await handler(**args), self.cfg.tool_result_chars)
    except taskbridge.TaskError as exc:
      return f"error: {exc}"
    except (
        AttributeError,
        KeyError,
        TypeError,
        ValueError,
        RuntimeError,
    ) as exc:
      return f"error: {type(exc).__name__}: {exc}"

  def find_mcp(self, query: str) -> str:
    """按关键词搜索匹配的 MCP 工具并返回参数定义。"""
    words = [w for w in re.split(r"[^a-z0-9]+", query.lower()) if w]

    def _score(item: tuple[str, tuple[MCPServer, dict[str, Any]]]) -> int:
      name, (_, spec) = item
      text = f"{name} {spec.get('description') or ''}".lower()
      return (
          (query == name) * 100
          + sum(w in name.lower() for w in words) * 3
          + sum(w in text for w in words)
      )

    best = [
        item
        for item in sorted(self.mcp.items(), key=_score, reverse=True)[:8]
        if _score(item) > 0
    ]
    if not best:
      return f"no MCP tool matches {query!r}"
    found = [
        f"{name}: {(t.get('description') or '')[:400]}\nparameters:"
        f" {json.dumps(t.get('inputSchema') or {})}"
        for name, (_, t) in best
    ]
    while len(found) > 1 and len("\n\n".join(found)) > self.cfg.tool_result_chars:
      found.pop()
    return "\n\n".join(found)

  async def bash(self, command: str, timeout_sec: int = 120) -> str:
    """在任务容器中执行 `bash -c` 命令，自动按剩余时间限幅。"""
    cap = int(self.session.limits.get("exec_timeout_sec") or 600)
    left = self.session.time_left()
    if left is not None:
      cap = min(cap, max(1, int(left - self.cfg.finish_margin_sec)))
    result = await self.session.exec(
        command, taskbridge.positive_int(timeout_sec, 120, cap)
    )
    note = " (timed out)" if result.get("timed_out") else ""
    return (
        f"exit code {result['exit_code']}{note}\n"
        f"{result['output'] or '(no output)'}"
    )

  async def read_file(
      self, path: str, offset: int | None = None, limit: int | None = None
  ) -> str:
    """读取容器内文本文件，支持行号分页；二进制文件给出清晰工具指引。"""
    resolved = self.path(path)
    ext = posixpath.splitext(resolved)[1].lower()
    data = await self.session.read_file(resolved)
    if ext in IMAGE_EXTS | DOC_VISUAL_EXTS or b"\x00" in data[:8192]:
      hint = (
          "use inspect_visual(path=...) to view pages/drawings, or bash"
          " (python3) to extract tables/text"
          if ext in IMAGE_EXTS | DOC_VISUAL_EXTS
          else "inspect with bash (python3, unzip -l, etc.) or check_deliverables"
      )
      return f"{path} is a binary file ({len(data)} bytes); {hint}."
    text = data.decode("utf-8", "replace")
    if not text:
      return "(empty file)"
    if offset is None and limit is None:
      return text
    lines = text.splitlines()
    start = max(1, int(offset or 1)) - 1
    count = max(1, int(limit or 400))
    sliced = lines[start : start + count]
    numbered = "\n".join(f"{start + i + 1} | {ln}" for i, ln in enumerate(sliced))
    if start + count < len(lines):
      numbered += f"\n... ({len(lines) - (start + count)} more lines)"
    return numbered or "(range past EOF)"

  async def write_file(
      self, path: str, content: str, append: bool = False
  ) -> str:
    """写入或追加容器内文本文件并记录文件路径。"""
    resolved = self.path(path)
    size = await self.session.write_file(resolved, content, append=bool(append))
    self._record_touch(resolved)
    return f"{path} now holds {size} bytes"

  async def edit_file(
      self, path: str, old_text: str, new_text: str, replace_all: bool = False
  ) -> str:
    """对容器内文本文件做精确字符串替换并记录路径。"""
    resolved = self.path(path)
    text = (await self.session.read_file(resolved)).decode("utf-8")
    count = text.count(old_text) if old_text else 0
    if count == 0:
      return f"error: old_text was not found in {path}"
    if count > 1 and not replace_all:
      return (
          f"error: old_text occurs {count} times in {path}; add context or set"
          " replace_all=true"
      )
    updated = text.replace(old_text, new_text, -1 if replace_all else 1)
    await self.session.write_file(resolved, updated)
    self._record_touch(resolved)
    return f"replaced {count if replace_all else 1} occurrence(s) in {path}"

  async def inspect_visual(
      self,
      path: str,
      page: int = 1,
      crop: list[float] | None = None,
      dpi: int | None = None,
  ) -> str:
    """渲染工程图纸或文档页面并放入多模态待发送队列。"""
    resolved = self.path(path)
    ext = posixpath.splitext(resolved)[1].lower()
    use_dpi = min(max(72, int(dpi or self.cfg.default_pdf_dpi)), self.cfg.max_pdf_dpi)
    total_pages: int | None = 1

    if ext in IMAGE_EXTS:
      raw_bytes = await self.session.read_file(resolved)
    elif ext in DOC_VISUAL_EXTS:
      tmpdir = f"/tmp/.ple_vis_{os.getpid()}_{len(self.pending_visuals)}"
      cmd = (
          f"python3 -c {shlex.quote(RENDER_PAGE_SCRIPT)} "
          f"{shlex.quote(resolved)} {shlex.quote(tmpdir)} {int(page)} {use_dpi}"
      )
      try:
        res = await self.session.exec(cmd, timeout_sec=180)
        if res.get("exit_code") != 0:
          return f"error rendering {path}: {(res.get('output') or '')[-400:]}"
        meta = json.loads((res.get("output") or "").strip().splitlines()[-1])
        if not meta.get("ok"):
          return f"error rendering {path}: {meta.get('error')}"
        total_pages = meta.get("total_pages")
        raw_bytes = await self.session.read_file(meta["png"])
      finally:
        await self.session.exec(f"rm -rf {shlex.quote(tmpdir)}", timeout_sec=15)
    else:
      return f"error: unsupported visual format {ext or '(none)'} for {path}"

    data_uri, w, h = prepare_image_data_uri(
        raw_bytes,
        crop=crop,
        max_side=self.cfg.max_image_side_px,
        max_bytes=self.cfg.max_image_bytes,
    )
    crop_tag = f" crop={crop}" if crop else ""
    page_tag = f" page={page}/{total_pages or '?'}" if ext in DOC_VISUAL_EXTS else ""
    label = f"{path}{page_tag}{crop_tag} ({w}x{h})"
    self.pending_visuals.append((label, data_uri))
    return f"loaded visual: {label}"

  async def discover_modified_paths(self) -> list[str]:
    """发现相对启动基线新建或发生字节/时间变化的文件路径。"""
    discovered: list[str] = list(self.touched_paths)
    if self.baseline_files:
      cmd = (
          f"python3 -c {shlex.quote(DISCOVER_MODIFIED_SCRIPT)} "
          f"{shlex.quote(json.dumps(self.baseline_files))} "
          f"{shlex.quote(json.dumps(self.snapshot_roots))}"
      )
      try:
        res = await self.session.exec(cmd, timeout_sec=30)
        if res.get("exit_code") == 0:
          extra = json.loads((res.get("output") or "[]").strip().splitlines()[-1])
          for fp in extra:
            if fp not in discovered:
              discovered.append(fp)
      except (taskbridge.TaskError, ValueError):
        pass
    return discovered

  async def audit_deliverables(
      self, paths: list[str] | None = None
  ) -> dict[str, Any]:
    """在容器内运行零外部依赖确定性审计，返回结构化错误/警告/摘要结果。"""
    if paths:
      targets = [self.path(p) for p in paths]
    else:
      targets = await self.discover_modified_paths()
      for fp in self.expected_deliverables:
        if fp not in targets:
          targets.append(fp)
    if not targets:
      return {
          "targets": [],
          "errors": ["no modified or touched deliverable paths found yet"],
          "warnings": [],
          "notes": [],
          "report": "[ERROR] no modified or touched deliverable paths found yet",
      }
    cmd = (
        f"python3 -c {shlex.quote(DELIVERABLE_AUDIT_SCRIPT)} "
        f"{shlex.quote(json.dumps(targets))}"
    )
    res = await self.session.exec(cmd, timeout_sec=60)
    if res.get("exit_code") != 0:
      err = (res.get("output") or "deliverable audit failed").strip()
      return {
          "targets": targets,
          "errors": [err],
          "warnings": [],
          "notes": [],
          "report": f"[ERROR] {err}",
      }
    data = json.loads((res.get("output") or "{}").strip().splitlines()[-1])
    errors = data.get("errors") or []
    warnings = data.get("warnings") or []
    notes = data.get("notes") or []
    lines = (
        [f"[ERROR] {e}" for e in errors]
        + [f"[WARN] {w}" for w in warnings]
        + [f"[OK] {n}" for n in notes]
    )
    return {
        "targets": targets,
        "errors": errors,
        "warnings": warnings,
        "notes": notes,
        "report": "\n".join(lines) or "(no deliverable findings)",
    }

  async def check_deliverables(self, paths: list[str] | None = None) -> str:
    """工具入口：返回人类与模型可读的交付物质量体检报告。"""
    audit = await self.audit_deliverables(paths)
    return audit["report"]
