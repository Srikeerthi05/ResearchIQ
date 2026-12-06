import os
from pathlib import Path
import numpy as np


MODEL_NAME = "all-MiniLM-L6-v2"

MODEL_DIR = Path(__file__).parent / "models" / "minilm"

# Shared model instances
_model = None
_sess = None
_tok = None


# ==========================================
# TORCH BACKEND (Existing local mode)
# ==========================================

def get_embedding_model():

    global _model

    if _model is None:

        from sentence_transformers import SentenceTransformer

        print("Loading Torch embedding model...")
        _model = SentenceTransformer(MODEL_NAME)

    return _model


def embed_torch(texts):

    model = get_embedding_model()

    embeddings = model.encode(
        texts,
        normalize_embeddings=True,
        convert_to_numpy=True
    )

    return np.asarray(
        embeddings,
        dtype="float32"
    )


# ==========================================
# ONNX BACKEND (Cloud mode)
# ==========================================

def load_onnx_model():

    global _sess, _tok

    if _sess is None:

        import onnxruntime as ort
        from tokenizers import Tokenizer

        print("Loading ONNX embedding model...")

        _tok = Tokenizer.from_file(
            str(MODEL_DIR / "tokenizer.json")
        )

        _tok.enable_truncation(max_length=256)
        _tok.enable_padding()

        _sess = ort.InferenceSession(
            str(MODEL_DIR / "onnx" / "model.onnx"),
            providers=["CPUExecutionProvider"]
        )


def embed_onnx(texts):

    if not texts:
        return np.empty((0, 384), dtype="float32")

    load_onnx_model()

    encoded = _tok.encode_batch(texts)

    ids = np.array(
        [e.ids for e in encoded],
        dtype=np.int64
    )

    mask = np.array(
        [e.attention_mask for e in encoded],
        dtype=np.int64
    )

    feeds = {
        "input_ids": ids,
        "attention_mask": mask
    }

    input_names = {
        i.name for i in _sess.get_inputs()
    }

    if "token_type_ids" in input_names:
        feeds["token_type_ids"] = np.zeros_like(ids)

    # Token-level embeddings
    output = _sess.run(None, feeds)[0]

    # Mean pooling
    m = mask[..., None].astype(np.float32)

    pooled = (
        (output * m).sum(axis=1)
        / np.clip(m.sum(axis=1), 1e-9, None)
    )

    # L2 normalization
    pooled /= np.clip(
        np.linalg.norm(
            pooled,
            axis=1,
            keepdims=True
        ),
        1e-12,
        None
    )

    return pooled.astype(np.float32)


# ==========================================
# EMBEDDING BACKEND SWITCH
# ==========================================

def generate_embeddings(texts):

    if not texts:
        return np.empty((0, 384), dtype="float32")

    backend = os.getenv(
        "EMBEDDING_BACKEND",
        "torch"
    ).lower()

    if backend == "torch":
        return embed_torch(texts)

    if backend == "onnx":
        return embed_onnx(texts)

    raise ValueError("Invalid EMBEDDING_BACKEND")