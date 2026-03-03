"""Parse source files into function/class chunks (or one file chunk as fallback)."""
import ast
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
    Uses Python ast for .py files; other languages fall back to a single file chunk.
    On parse error, returns one file-level chunk.
    """
    if not content:
        return [_file_chunk(path, content, 1, 0)]

    lines = content.splitlines()
    last_line = len(lines)

    if path.endswith(".py"):
        try:
            return _parse_python(content, lines, path)
        except SyntaxError:
            pass
    # Unsupported extension or parse error: one chunk per file
    return [_file_chunk(path, content, 1, last_line)]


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
    # Convert to 0-based slice: [start_line-1:end_line]
    start = max(0, start_line - 1)
    end = min(len(lines), end_line)
    return "\n".join(lines[start:end])


def _parse_python(content: str, lines: list[str], path: str) -> list[ChunkDescriptor]:
    """Extract top-level FunctionDef and ClassDef nodes; return descriptors."""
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
