"""python -m genesis.cenarios            lista o catálogo
python -m genesis.cenarios --js ARQ   grava o catálogo para o Studio abrir sem servidor"""
from __future__ import annotations

import argparse
import json
from pathlib import Path

from . import catalogo


def main(argv=None) -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--js", default=None, help="ex.: studio/data/catalogo.js")
    args = ap.parse_args(argv)
    cat = catalogo()
    if args.js:
        Path(args.js).parent.mkdir(parents=True, exist_ok=True)
        Path(args.js).write_text("window.GENESIS_CATALOGO=" + json.dumps(cat, ensure_ascii=False) + ";\n", encoding="utf-8")
        print(f"{args.js}: {len(cat)} cenários")
        return
    from ..run import listar
    print(listar())


if __name__ == "__main__":
    main()
