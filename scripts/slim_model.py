"""Trim multilingual-e5-small to the scripts this service needs.

Two thirds of the model file is a lookup table with one row per word piece, and
most rows are for scripts such as Chinese or Arabic. Dropping them leaves the
vectors for Latin and Devanagari text unchanged and halves the memory needed.

Usage: slim_model.py <source dir> <target dir>
"""
import json
import sys
import unicodedata
from pathlib import Path

import numpy as np
import onnx
from onnx import numpy_helper

KEEP_SCRIPTS = ("LATIN", "DEVANAGARI")


def wanted(piece: str) -> bool:
    for ch in piece:
        if unicodedata.category(ch)[0] in "LM":
            name = unicodedata.name(ch, "")
            if not name.startswith(KEEP_SCRIPTS + ("COMBINING", "FEMININE", "MASCULINE", "MICRO")):
                return False
    return True


def main(src: Path, dst: Path) -> None:
    tok = json.loads((src / "tokenizer.json").read_text())
    vocab = tok["model"]["vocab"]
    special = {t["content"] for t in tok["added_tokens"]}
    keep = [i for i, (piece, _) in enumerate(vocab) if piece in special or wanted(piece)]
    tok["model"]["vocab"] = [vocab[i] for i in keep]
    new_id = {vocab[old][0]: new for new, old in enumerate(keep)}
    for t in tok["added_tokens"]:
        t["id"] = new_id[t["content"]]
    assert [vocab[i][0] for i in keep[:4]] == ["<s>", "<pad>", "</s>", "<unk>"]

    model = onnx.load(src / "model_quantized.onnx")
    tables = [t for t in model.graph.initializer if len(t.dims) == 2 and t.dims[0] >= len(vocab)]
    assert len(tables) == 1, "expected exactly one word table"
    table = tables[0]
    table.CopyFrom(numpy_helper.from_array(np.ascontiguousarray(numpy_helper.to_array(table)[keep]), table.name))

    dst.mkdir(parents=True, exist_ok=True)
    onnx.save(model, dst / "model.onnx")
    (dst / "tokenizer.json").write_text(json.dumps(tok, ensure_ascii=False))
    print(f"kept {len(keep)} of {len(vocab)} word pieces")


if __name__ == "__main__":
    main(Path(sys.argv[1]), Path(sys.argv[2]))
