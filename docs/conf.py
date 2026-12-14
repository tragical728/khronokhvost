"""Сборка HTML-документации Хронохвоста."""

import os
import sys

sys.path.insert(0, os.path.abspath(".."))

project = "Хронохвост"
author = "Danil Tragic"
copyright = "2026, Danil Tragic"
release = "1.0.0"
language = "ru"

extensions = [
    "sphinx.ext.autodoc",
    "sphinx.ext.napoleon",
    "sphinx.ext.viewcode",
]

autodoc_mock_imports = ["pygame"]
autoclass_content = "class"
autodoc_member_order = "bysource"
napoleon_google_docstring = True
napoleon_numpy_docstring = False

exclude_patterns = ["html", "_build"]
html_theme = "alabaster"
html_static_path = []
