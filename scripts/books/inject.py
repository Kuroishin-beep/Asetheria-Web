"""Inject (or refresh) book-enhance.js/.css into the codex books between ASE-ENHANCE markers.

usage: python scripts/books/inject.py public/books/dm-codex.html public/books/players-guide.html
"""
import os, re, sys

here = os.path.dirname(os.path.abspath(__file__))
js = open(os.path.join(here, "book-enhance.js"), encoding="utf-8").read()
css = open(os.path.join(here, "book-enhance.css"), encoding="utf-8").read()
block = f"<!-- ASE-ENHANCE:start -->\n<style>\n{css}</style>\n<script>\n{js}</script>\n<!-- ASE-ENHANCE:end -->\n"

for path in sys.argv[1:]:
    h = open(path, encoding="utf-8").read()
    h = re.sub(r"<!-- ASE-ENHANCE:start -->.*?<!-- ASE-ENHANCE:end -->\n?", "", h, flags=re.S)
    i = h.rindex("</body>")
    h = h[:i] + block + h[i:]
    open(path, "w", encoding="utf-8").write(h)
    print("injected", path)
