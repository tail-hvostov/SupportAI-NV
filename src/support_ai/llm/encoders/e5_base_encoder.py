from support_ai.llm.encoders.base_encoder import *
from sentence_transformers import SentenceTransformer
import torch
from support_ai.config import settings
from typing import Literal
from pydantic import BaseModel

class E5BaseEncoderConfig(BaseModel):
    model_path : str = 'intfloat/multilingual-e5-base'
    batch_device : list[str] | None = None
    batch_chunk_size : int = 256
    device : Literal["cpu", "cuda", "mps", "npu"] = "cpu"
    main_gpu : int = 0

class E5BaseEncoder(BaseEncoder):
    """Реализация энкодера для intfloat/multilingual-e5-base."""

    encoder : SentenceTransformer
    batch_device : list[str] | None
    batch_chunk_size : int
    main_device : str

    def __init__(self):
        config = E5BaseEncoderConfig.model_validate(settings.get("e5_base_encoder") or {})

        self.batch_device = config.batch_device
        self.batch_chunk_size = config.batch_chunk_size

        device = config.device
        if device == "cuda":
            if torch.cuda.is_available():
                device = f"cuda:{config.main_gpu}"
            else:
                device = "cpu"
        if (device == "mps") and not torch.mps.is_available():
            device = "cpu"
        self.main_device = device

        #Мой эмбеддер использует xlmr, а Llama в него не может
        self.encoder = SentenceTransformer(
            config.model_path,
            device=device
        )
        self.encoder.prompts = { # pyright: ignore[reportAttributeAccessIssue]
            'query': 'query: ',
            'passage': 'passage: '
        }

    def encode_query(self, inp : str | list[str]) -> np.ndarray:
        if isinstance(inp, str) and (len(inp) >= self.batch_chunk_size):
            embedding = self.encoder.encode_query(
                inp,
                normalize_embeddings=True,
                device=self.batch_device, # pyright: ignore[reportArgumentType]
                chunk_size=self.batch_chunk_size,
                prompt_name='query'
            )
        else:
            embedding = self.encoder.encode_query(
                inp,
                normalize_embeddings=True,
                device=self.main_device,
                prompt_name='query'
            )
        return embedding # pyright: ignore[reportReturnType]
    
    def encode_passage(self, inp : str | list[str]) -> np.ndarray:
        if isinstance(inp, str) and (len(inp) >= self.batch_chunk_size):
            embedding = self.encoder.encode_document(
                inp, 
                normalize_embeddings=True,
                device=self.batch_device, # pyright: ignore[reportArgumentType]
                chunk_size=self.batch_chunk_size,
                prompt_name='passage'
            )
        else:
            embedding = self.encoder.encode_document(
                inp,
                normalize_embeddings=True,
                device=self.main_device,
                prompt_name='passage'
            )
        return embedding # pyright: ignore[reportReturnType]
    
    def get_embedding_size(self) -> int:
        return self.encoder.get_embedding_dimension() # type: ignore
