"""Sentence vectors from multilingual-e5-small, run on the CPU of this same server."""
import threading

import numpy as np
import onnxruntime as ort
from tokenizers import Tokenizer

from . import config

_lock = threading.Lock()
_tokenizer = None
_session = None


def _load() -> None:
    global _tokenizer, _session
    if _session is not None:
        return
    _tokenizer = Tokenizer.from_file(str(config.MODEL_DIR / "tokenizer.json"))
    _tokenizer.enable_truncation(384)
    options = ort.SessionOptions()
    options.intra_op_num_threads = options.inter_op_num_threads = 1
    options.enable_cpu_mem_arena = False  # keeps the process inside a 512 MB server
    options.enable_mem_pattern = False
    options.add_session_config_entry("session.disable_prepacking", "1")
    _session = ort.InferenceSession(str(config.MODEL_DIR / "model.onnx"), options,
                                    providers=["CPUExecutionProvider"])


def vectors(texts: list[str], kind: str) -> np.ndarray:
    """kind is "query" or "passage"; the model was trained with these prefixes."""
    with _lock:
        _load()
        encoded = [_tokenizer.encode(f"{kind}: {t}").ids for t in texts]
        width = max(map(len, encoded))
        ids = np.ones((len(texts), width), np.int64)
        mask = np.zeros_like(ids)
        for i, e in enumerate(encoded):
            ids[i, :len(e)] = e
            mask[i, :len(e)] = 1
        hidden = _session.run(None, {"input_ids": ids, "attention_mask": mask,
                                     "token_type_ids": np.zeros_like(ids)})[0]
    pooled = (hidden * mask[..., None]).sum(1) / mask.sum(1, keepdims=True)
    return (pooled / np.linalg.norm(pooled, axis=1, keepdims=True)).astype(np.float32)
