# Run from gh-pages with a sibling Week 3 checkout.
from pathlib import Path
src=Path('../week3/main.py').read_text()
worker=Path('../week3/worker.py').read_text()
import ast
nodes=ast.parse(src).body
parts=['''from __future__ import annotations
import sqlite3, json
from uuid import uuid4
from contextlib import closing
from types import SimpleNamespace
db_path="demo.db"
MAX_STOCK=2**63-1
class HTTPException(Exception): pass''']
for node in nodes:
    if isinstance(node,(ast.With,ast.FunctionDef)):
        parts.append(ast.get_source_segment(src,node))
parts.append(worker[worker.index('def process_order'):worker.index('def main')])
Path('engine.py').write_text('\n\n'.join(parts))
