"""Tests for chunking.parser."""
import pytest

from chunking.parser import parse_file_to_chunks


def test_python_one_function_one_class():
    """Parse Python file with one function and one class yields two chunks with correct metadata."""
    content = '''"""Module docstring."""
x = 1

def foo(a, b):
    return a + b

class Bar:
    def __init__(self):
        pass
'''
    chunks = parse_file_to_chunks("mymod.py", content)
    assert len(chunks) == 2
    fn_chunk = next(c for c in chunks if c.chunk_type == "function")
    class_chunk = next(c for c in chunks if c.chunk_type == "class")
    assert fn_chunk.name == "foo"
    assert fn_chunk.start_line == 5
    assert fn_chunk.end_line == 6
    assert "def foo(a, b):" in fn_chunk.content
    assert "return a + b" in fn_chunk.content
    assert class_chunk.name == "Bar"
    assert class_chunk.start_line == 8
    assert class_chunk.end_line == 10
    assert "class Bar:" in class_chunk.content
    assert "__init__" in class_chunk.content


def test_python_invalid_syntax_fallback():
    """Invalid Python falls back to one file chunk."""
    content = "def broken(\n  no closing"
    chunks = parse_file_to_chunks("bad.py", content)
    assert len(chunks) == 1
    assert chunks[0].chunk_type == "file"
    assert chunks[0].name == "bad.py"
    assert chunks[0].start_line == 1
    assert chunks[0].content == content


def test_txt_file_fallback():
    """Non-Python file yields one file chunk."""
    content = "hello\nworld\n"
    chunks = parse_file_to_chunks("readme.txt", content)
    assert len(chunks) == 1
    assert chunks[0].chunk_type == "file"
    assert chunks[0].name == "readme.txt"
    assert chunks[0].start_line == 1
    assert chunks[0].end_line == 2
    assert chunks[0].content == content


def test_python_empty_module_fallback():
    """Python file with no top-level function/class yields one file chunk."""
    content = "import os\nx = 42\n"
    chunks = parse_file_to_chunks("script.py", content)
    assert len(chunks) == 1
    assert chunks[0].chunk_type == "file"
    assert chunks[0].content == content


def test_empty_content():
    """Empty content yields one file chunk."""
    chunks = parse_file_to_chunks("any.py", "")
    assert len(chunks) == 1
    assert chunks[0].chunk_type == "file"
    assert chunks[0].start_line == 1
    assert chunks[0].end_line == 0
    assert chunks[0].content == ""
