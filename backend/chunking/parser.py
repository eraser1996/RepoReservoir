"""Parse source files into function/class chunks (or one file chunk as fallback)."""
import ast
import re
from dataclasses import dataclass
from typing import Literal


@dataclass
class ChunkDescriptor:
    """One chunk: a function, a class, or a whole file."""
    chunk_type: Literal["function", "class", "file"]
    name: str
    start_line: int
    end_line: int
    content: str


def parse_file_to_chunks(path: str, content: str) -> list[ChunkDescriptor]:
    """
    Parse a file into a list of chunk descriptors (functions/classes or one file chunk).
    Dispatches by extension: Python (ast), JS/TS, Go, Java, C#, Rust, Ruby, PHP (regex + braces).
    On parse error or unknown extension, returns one file-level chunk.
    """
    if not content:
        return [_file_chunk(path, content, 1, 0)]

    lines = content.splitlines()
    last_line = len(lines)
    ext = _extension(path)

    try:
        if ext == "py":
            return _parse_python(content, lines, path)
        if ext in ("js", "mjs", "cjs", "ts", "mts", "cts"):
            return _parse_js_ts(lines, path)
        if ext == "go":
            return _parse_go(lines, path)
        if ext == "java":
            return _parse_java(lines, path)
        if ext == "cs":
            return _parse_csharp(lines, path)
        if ext == "rs":
            return _parse_rust(lines, path)
        if ext == "rb":
            return _parse_ruby(lines, path)
        if ext == "php":
            return _parse_php(lines, path)
    except Exception:
        pass
    return [_file_chunk(path, content, 1, last_line)]


def _extension(path: str) -> str:
    """Return lowercased extension without dot, or empty."""
    if "." not in path:
        return ""
    return path.rsplit(".", 1)[-1].lower()


def _file_chunk(path: str, content: str, start_line: int, end_line: int) -> ChunkDescriptor:
    """Build a single file-level chunk."""
    name = path.split("/")[-1] if "/" in path else path
    return ChunkDescriptor(
        chunk_type="file",
        name=name,
        start_line=start_line,
        end_line=end_line,
        content=content,
    )


def _slice_lines(lines: list[str], start_line: int, end_line: int) -> str:
    """Extract content for 1-based inclusive start_line..end_line."""
    if not lines or end_line < start_line:
        return ""
    start = max(0, start_line - 1)
    end = min(len(lines), end_line)
    return "\n".join(lines[start:end])


def _find_brace_end(lines: list[str], start_idx: int) -> int:
    """From start_idx (0-based), find line with first { then return 0-based index of matching }."""
    depth = 0
    for i in range(start_idx, len(lines)):
        line = lines[i]
        for c in line:
            if c == "{":
                depth += 1
            elif c == "}":
                depth -= 1
                if depth == 0:
                    return i
    return len(lines) - 1


# --- Python (AST) ---


def _parse_python(content: str, lines: list[str], path: str) -> list[ChunkDescriptor]:
    tree = ast.parse(content)
    chunks: list[ChunkDescriptor] = []
    for node in tree.body:
        if isinstance(node, ast.FunctionDef):
            end_line = getattr(node, "end_lineno", node.lineno) or node.lineno
            chunk_content = _slice_lines(lines, node.lineno, end_line)
            chunks.append(ChunkDescriptor(
                chunk_type="function",
                name=node.name,
                start_line=node.lineno,
                end_line=end_line,
                content=chunk_content,
            ))
        elif isinstance(node, ast.ClassDef):
            end_line = getattr(node, "end_lineno", node.lineno) or node.lineno
            chunk_content = _slice_lines(lines, node.lineno, end_line)
            chunks.append(ChunkDescriptor(
                chunk_type="class",
                name=node.name,
                start_line=node.lineno,
                end_line=end_line,
                content=chunk_content,
            ))
    if not chunks:
        return [_file_chunk(path, content, 1, len(lines))]
    return chunks


# --- JavaScript / TypeScript (regex + braces) ---

# Top-level: function name(, async function name(, class Name {, name = function (, name = async function (
_JS_FUNCTION_RE = re.compile(r"^\s*(?:async\s+)?function\s+(\w+)\s*\(")
_JS_CLASS_RE = re.compile(r"^\s*class\s+(\w+)")
_JS_ASSIGN_FN_RE = re.compile(r"^\s*(?:export\s+)?(?:const|let|var)\s+(\w+)\s*=\s*(?:async\s+)?function\s*\(")


def _parse_js_ts(lines: list[str], path: str) -> list[ChunkDescriptor]:
    chunks: list[ChunkDescriptor] = []
    i = 0
    while i < len(lines):
        line = lines[i]
        m = _JS_CLASS_RE.match(line)
        if m:
            end_idx = _find_brace_end(lines, i)
            chunks.append(ChunkDescriptor(
                chunk_type="class",
                name=m.group(1),
                start_line=i + 1,
                end_line=end_idx + 1,
                content=_slice_lines(lines, i + 1, end_idx + 1),
            ))
            i = end_idx + 1
            continue
        m = _JS_FUNCTION_RE.match(line) or _JS_ASSIGN_FN_RE.match(line)
        if m:
            end_idx = _find_brace_end(lines, i)
            chunks.append(ChunkDescriptor(
                chunk_type="function",
                name=m.group(1),
                start_line=i + 1,
                end_line=end_idx + 1,
                content=_slice_lines(lines, i + 1, end_idx + 1),
            ))
            i = end_idx + 1
            continue
        i += 1
    if not chunks:
        return [_file_chunk(path, "\n".join(lines), 1, len(lines))]
    return chunks


# --- Go (func) ---

_GO_FUNC_RE = re.compile(r"^\s*func\s+(?:\([^)]*\)\s+)?(\w+)\s*\(")


def _parse_go(lines: list[str], path: str) -> list[ChunkDescriptor]:
    chunks: list[ChunkDescriptor] = []
    i = 0
    while i < len(lines):
        m = _GO_FUNC_RE.match(lines[i])
        if m:
            end_idx = _find_brace_end(lines, i)
            chunks.append(ChunkDescriptor(
                chunk_type="function",
                name=m.group(1),
                start_line=i + 1,
                end_line=end_idx + 1,
                content=_slice_lines(lines, i + 1, end_idx + 1),
            ))
            i = end_idx + 1
        else:
            i += 1
    if not chunks:
        return [_file_chunk(path, "\n".join(lines), 1, len(lines))]
    return chunks


# --- Java (class, interface, enum) ---

_JAVA_CLASS_RE = re.compile(r"^\s*(?:public\s+|private\s+|protected\s+)?(?:static\s+)?(?:abstract\s+)?(?:final\s+)?(?:class|interface|enum)\s+(\w+)")


def _parse_java(lines: list[str], path: str) -> list[ChunkDescriptor]:
    chunks: list[ChunkDescriptor] = []
    i = 0
    while i < len(lines):
        m = _JAVA_CLASS_RE.match(lines[i])
        if m:
            end_idx = _find_brace_end(lines, i)
            chunks.append(ChunkDescriptor(
                chunk_type="class",
                name=m.group(1),
                start_line=i + 1,
                end_line=end_idx + 1,
                content=_slice_lines(lines, i + 1, end_idx + 1),
            ))
            i = end_idx + 1
        else:
            i += 1
    if not chunks:
        return [_file_chunk(path, "\n".join(lines), 1, len(lines))]
    return chunks


# --- C# (class, struct, interface, and top-level methods when outside class) ---

_CS_DECL_RE = re.compile(r"^\s*(?:public\s+|private\s+|internal\s+|protected\s+)?(?:static\s+)?(?:readonly\s+)?(?:sealed\s+)?(?:abstract\s+)?(?:class|struct|interface)\s+(\w+)")


def _parse_csharp(lines: list[str], path: str) -> list[ChunkDescriptor]:
    chunks: list[ChunkDescriptor] = []
    i = 0
    while i < len(lines):
        m = _CS_DECL_RE.match(lines[i])
        if m:
            end_idx = _find_brace_end(lines, i)
            chunks.append(ChunkDescriptor(
                chunk_type="class",
                name=m.group(1),
                start_line=i + 1,
                end_line=end_idx + 1,
                content=_slice_lines(lines, i + 1, end_idx + 1),
            ))
            i = end_idx + 1
        else:
            i += 1
    if not chunks:
        return [_file_chunk(path, "\n".join(lines), 1, len(lines))]
    return chunks


# --- Rust (fn, impl, mod) ---

_RS_FN_RE = re.compile(r"^\s*(?:pub\s+)?(?:async\s+)?fn\s+(\w+)\s*[<(]")
_RS_IMPL_RE = re.compile(r"^\s*(?:pub\s+)?impl\s+(?:(\w+)\s+for\s+(\w+)|(\w+))\s*\{?")
_RS_MOD_RE = re.compile(r"^\s*(?:pub\s+)?mod\s+(\w+)")


def _parse_rust(lines: list[str], path: str) -> list[ChunkDescriptor]:
    chunks: list[ChunkDescriptor] = []
    i = 0
    while i < len(lines):
        line = lines[i]
        m = _RS_IMPL_RE.match(line)
        if m:
            name = m.group(1) or m.group(3) or "impl"
            if m.group(2):
                name = f"{m.group(2)} for {m.group(1)}"
            end_idx = _find_brace_end(lines, i)
            chunks.append(ChunkDescriptor(
                chunk_type="class",
                name=name,
                start_line=i + 1,
                end_line=end_idx + 1,
                content=_slice_lines(lines, i + 1, end_idx + 1),
            ))
            i = end_idx + 1
            continue
        m = _RS_FN_RE.match(line)
        if m:
            end_idx = _find_brace_end(lines, i)
            chunks.append(ChunkDescriptor(
                chunk_type="function",
                name=m.group(1),
                start_line=i + 1,
                end_line=end_idx + 1,
                content=_slice_lines(lines, i + 1, end_idx + 1),
            ))
            i = end_idx + 1
            continue
        m = _RS_MOD_RE.match(line)
        if m:
            end_idx = _find_brace_end(lines, i) if "{" in line else i
            chunks.append(ChunkDescriptor(
                chunk_type="file",
                name=m.group(1),
                start_line=i + 1,
                end_line=end_idx + 1,
                content=_slice_lines(lines, i + 1, end_idx + 1),
            ))
            i = end_idx + 1
            continue
        i += 1
    if not chunks:
        return [_file_chunk(path, "\n".join(lines), 1, len(lines))]
    return chunks


# --- Ruby (def, class, module) ---

_RB_DEF_RE = re.compile(r"^\s*def\s+(?:self\.)?(\w+)")
_RB_CLASS_RE = re.compile(r"^\s*class\s+(\w+)")
_RB_MODULE_RE = re.compile(r"^\s*module\s+(\w+)")


def _find_ruby_end(lines: list[str], start_idx: int) -> int:
    """Find the line index (0-based) of the matching 'end' for def/class/module at start_idx."""
    depth = 0
    for i in range(start_idx, len(lines)):
        line = lines[i]
        stripped = line.strip()
        if stripped.startswith("def ") or stripped.startswith("class ") or stripped.startswith("module "):
            depth += 1
        elif stripped == "end":
            depth -= 1
            if depth == 0:
                return i
    return len(lines) - 1


def _parse_ruby(lines: list[str], path: str) -> list[ChunkDescriptor]:
    chunks: list[ChunkDescriptor] = []
    i = 0
    while i < len(lines):
        line = lines[i]
        m = _RB_CLASS_RE.match(line) or _RB_MODULE_RE.match(line)
        if m:
            end_idx = _find_ruby_end(lines, i)
            chunks.append(ChunkDescriptor(
                chunk_type="class",
                name=m.group(1),
                start_line=i + 1,
                end_line=end_idx + 1,
                content=_slice_lines(lines, i + 1, end_idx + 1),
            ))
            i = end_idx + 1
            continue
        m = _RB_DEF_RE.match(line)
        if m:
            end_idx = _find_ruby_end(lines, i)
            chunks.append(ChunkDescriptor(
                chunk_type="function",
                name=m.group(1),
                start_line=i + 1,
                end_line=end_idx + 1,
                content=_slice_lines(lines, i + 1, end_idx + 1),
            ))
            i = end_idx + 1
            continue
        i += 1
    if not chunks:
        return [_file_chunk(path, "\n".join(lines), 1, len(lines))]
    return chunks


# --- PHP (function, class) ---

_PHP_FUNCTION_RE = re.compile(r"^\s*function\s+(\w+)\s*\(")
_PHP_CLASS_RE = re.compile(r"^\s*(?:abstract\s+)?(?:final\s+)?class\s+(\w+)")


def _parse_php(lines: list[str], path: str) -> list[ChunkDescriptor]:
    chunks: list[ChunkDescriptor] = []
    i = 0
    while i < len(lines):
        line = lines[i]
        m = _PHP_CLASS_RE.match(line)
        if m:
            end_idx = _find_brace_end(lines, i)
            chunks.append(ChunkDescriptor(
                chunk_type="class",
                name=m.group(1),
                start_line=i + 1,
                end_line=end_idx + 1,
                content=_slice_lines(lines, i + 1, end_idx + 1),
            ))
            i = end_idx + 1
            continue
        m = _PHP_FUNCTION_RE.match(line)
        if m:
            end_idx = _find_brace_end(lines, i)
            chunks.append(ChunkDescriptor(
                chunk_type="function",
                name=m.group(1),
                start_line=i + 1,
                end_line=end_idx + 1,
                content=_slice_lines(lines, i + 1, end_idx + 1),
            ))
            i = end_idx + 1
            continue
        i += 1
    if not chunks:
        return [_file_chunk(path, "\n".join(lines), 1, len(lines))]
    return chunks
