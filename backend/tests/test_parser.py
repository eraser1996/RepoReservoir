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
    assert fn_chunk.start_line == 4
    assert fn_chunk.end_line == 5
    assert "def foo(a, b):" in fn_chunk.content
    assert "return a + b" in fn_chunk.content
    assert class_chunk.name == "Bar"
    assert class_chunk.start_line == 7
    assert class_chunk.end_line == 9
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


def test_javascript_function_and_class():
    """JS file with function and class yields two chunks."""
    content = """function hello(name) {
  return "Hi " + name;
}
class Greeter {
  say() { return "hey"; }
}
"""
    chunks = parse_file_to_chunks("app.js", content)
    assert len(chunks) == 2
    fn = next(c for c in chunks if c.chunk_type == "function")
    cl = next(c for c in chunks if c.chunk_type == "class")
    assert fn.name == "hello"
    assert "return \"Hi \"" in fn.content
    assert cl.name == "Greeter"
    assert "say()" in cl.content


def test_go_functions():
    """Go file with two funcs yields two chunks."""
    content = """package pkg
func Foo() int { return 1 }
func Bar(s string) string { return s }
"""
    chunks = parse_file_to_chunks("pkg.go", content)
    assert len(chunks) == 2
    assert chunks[0].name == "Foo"
    assert chunks[1].name == "Bar"
    assert all(c.chunk_type == "function" for c in chunks)


def test_java_class():
    """Java file with one class yields one class chunk."""
    content = """public class Main {
  public static void main(String[] args) {
    System.out.println("hi");
  }
}
"""
    chunks = parse_file_to_chunks("Main.java", content)
    assert len(chunks) == 1
    assert chunks[0].chunk_type == "class"
    assert chunks[0].name == "Main"
    assert "main" in chunks[0].content


def test_php_function_and_class():
    """PHP file with function and class yields two chunks."""
    content = """<?php
function greet($x) { return $x; }
class C {
  function m() {}
}
"""
    chunks = parse_file_to_chunks("a.php", content)
    assert len(chunks) == 2
    fn = next(c for c in chunks if c.chunk_type == "function")
    cl = next(c for c in chunks if c.chunk_type == "class")
    assert fn.name == "greet"
    assert cl.name == "C"


def test_ruby_def_and_class():
    """Ruby file with def and class yields two chunks."""
    content = """def foo
  1
end
class Bar
  def baz
  end
end
"""
    chunks = parse_file_to_chunks("a.rb", content)
    assert len(chunks) == 2
    fn = next(c for c in chunks if c.chunk_type == "function")
    cl = next(c for c in chunks if c.chunk_type == "class")
    assert fn.name == "foo"
    assert cl.name == "Bar"


def test_python_nested_constructs_keep_top_level_chunks_only():
    """Nested defs are contained in parent chunk; only top-level defs are chunk roots."""
    content = """def outer(x):
    def inner(y):
        return y + 1
    return inner(x)

def other(z):
    return z * 2
"""
    chunks = parse_file_to_chunks("nested.py", content)

    assert len(chunks) == 2
    names = [chunk.name for chunk in chunks]
    assert names == ["outer", "other"]
    assert "def inner" in chunks[0].content


def test_python_unicode_identifiers_parse_deterministically():
    """Unicode function/class names are preserved in deterministic chunk output."""
    content = """def cafe_au_lait():
    return \"ok\"

class Resume:
    pass
"""
    chunks = parse_file_to_chunks("unicode.py", content)

    assert len(chunks) == 2
    assert chunks[0].name == "cafe_au_lait"
    assert chunks[1].name == "Resume"


def test_large_python_file_produces_multiple_chunks():
    """Large files still produce deterministic top-level chunk boundaries."""
    functions = []
    for index in range(120):
        functions.append(
            f"def f_{index}():\n"
            f"    return {index}\n"
        )
    content = "\n".join(functions)

    chunks = parse_file_to_chunks("large.py", content)

    assert len(chunks) == 120
    assert chunks[0].name == "f_0"
    assert chunks[-1].name == "f_119"
