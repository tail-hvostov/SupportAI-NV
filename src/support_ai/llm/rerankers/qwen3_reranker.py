from support_ai.llm.rerankers.base_reranker import *
from sentence_transformers import CrossEncoder
from support_ai.config import settings
from typing import Literal
import torch

class Qwen3RerankerConfig(BaseRerankerConfig):
    model_path : str = "Qwen/Qwen3-Reranker-0.6B"
    device : Literal["cpu", "cuda", "mps", "npu"] = "cpu"
    main_gpu : int = 0

class Qwen3Reranker(BaseReranker):
    model : CrossEncoder
    main_device : str

    def __init__(self):
        """
        Реализация реранкера для qwen3-reranker
        """
        config = Qwen3RerankerConfig.model_validate(settings.get("qwen3_reranker") or {})

        device = config.device
        if device == "cuda":
            if torch.cuda.is_available():
                device = f"cuda:{config.main_gpu}"
            else:
                device = "cpu"
        if (device == "mps") and not torch.mps.is_available():
            device = "cpu"
        self.main_device = device

        self.model = CrossEncoder(
            config.model_path,
            device=device
        )

    def rerank_documents(self, question : str, documents : list[str], prompt : str | None = None) -> Iterable[float]:
        pairs = [(question, doc) for doc in documents]
        scores = self.model.predict(
            pairs,
            prompt=prompt,
            activation_fn=torch.nn.Sigmoid(),
            convert_to_numpy=True
        )
        return scores