"""Local Qwen embeddings using the sealed benchmark's model settings."""
import numpy as np

MODEL = "Qwen/Qwen3-Embedding-0.6B"
REVISION = "97b0c614be4d77ee51c0cef4e5f07c00f9eb65b3"
DIMENSIONS = 1024


class Encoder:
    def __init__(self, device, offline=False):
        import torch
        from sentence_transformers import SentenceTransformer

        if device == "mps" and not torch.backends.mps.is_available():
            raise ValueError("MPS is unavailable. Use --device cpu to run on the CPU.")
        torch.manual_seed(11)
        self.device = device
        dtype = torch.float16 if device == "mps" else torch.float32
        self.model = SentenceTransformer(
            MODEL, revision=REVISION, device=device, local_files_only=offline,
            token=False, trust_remote_code=False,
            model_kwargs={"dtype": dtype, "use_safetensors": True},
        )
        self.model.max_seq_length = 512
        self.model.tokenizer.padding_side = "left"
        self.model[0].auto_model.config.use_cache = False
        self.model.eval()

    def __call__(self, texts):
        import torch

        with torch.inference_mode():
            encoded = self.model.encode(
                texts, batch_size=4, normalize_embeddings=True,
                show_progress_bar=False, convert_to_tensor=True,
            ).float().cpu().numpy()
        norms = np.linalg.norm(encoded, axis=1, keepdims=True)
        if not (np.isfinite(norms).all() and (norms > 0.99).all()):
            raise ValueError("The encoder returned invalid vectors.")
        return encoded / norms

    def documents(self, docs):
        lengths = []
        for start in range(0, len(docs), 256):
            batch = self.model.tokenizer(
                docs[start:start + 256], truncation=False, verbose=False)
            lengths.extend(map(len, batch["input_ids"]))
        ordered = sorted(range(len(docs)), key=lengths.__getitem__)
        vectors = np.empty((len(docs), DIMENSIONS), dtype=np.float32)
        for start in range(0, len(ordered), 256):
            ids = ordered[start:start + 256]
            vectors[ids] = self([docs[i] for i in ids])
        return vectors
