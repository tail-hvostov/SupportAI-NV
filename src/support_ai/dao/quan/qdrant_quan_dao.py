import numpy as np
import uuid
from qdrant_client import QdrantClient
from qdrant_client.models import (
    Distance,
    FieldCondition,
    Filter,
    MatchValue,
    PayloadSchemaType,
    PointStruct,
    Range,
    VectorParams,
    PointIdsList
)
from pydantic import BaseModel
from dataclasses import asdict
from datetime import date
from support_ai.dao.quan.base_quan_dao import BaseQuanDAO
from support_ai.dao.quan.structs import Quan, SignedQuan

class QdrantQuanDAOConfig(BaseModel):
    host : str = "localhost"
    port : int = 6333
    in_memory : bool = False
    collection : str

class QdrantQuanDAO(BaseQuanDAO):
    """
    DAO для вопросов-ответов, использующий Qdrant.
    Размер векторов embed_size токенов, метрика для нахождения схожих векторов - косинусное сходство.
    """

    client : QdrantClient
    embed_size : int
    collection_name : str
    QUESTION_FIELD : str = "question"
    RATING_FIELD : str = "rating"
    BATCH_SIZE = 1500

    def __init__(self, embed_size : int, config : QdrantQuanDAOConfig):
        self.collection_name = config.collection
        if config.in_memory:
            self.client = QdrantClient(":memory:")
        else:
            self.client = QdrantClient(host=config.host, port=config.port)
        self.embed_size = embed_size
        if not self.client.collection_exists(self.collection_name):
            self.client.create_collection(
                collection_name=self.collection_name,
                vectors_config=VectorParams(size=self.embed_size, distance=Distance.COSINE),
            )
            if not config.in_memory:
                #Индекс для поиска конкретного вопроса
                self.client.create_payload_index(
                    collection_name=self.collection_name,
                    field_name=self.QUESTION_FIELD,
                    field_schema=PayloadSchemaType.KEYWORD
                )

    @staticmethod
    def __create_quan_from_payload(payload : dict) -> Quan:
        result = Quan(**payload)
        if isinstance(result.rating_updated, str):
            result.rating_updated = date.fromisoformat(result.rating_updated)
        return result

    def add_data(self, vectors: np.ndarray, quans: list[Quan]):
        total = len(vectors)
        
        for start in range(0, total, self.BATCH_SIZE):
            end = min(start + self.BATCH_SIZE, total)
            
            # Берём срез массивов
            batch_vectors = vectors[start:end]
            batch_quans = quans[start:end]
            
            points = [
                PointStruct(
                    id=str(uuid.uuid4()), 
                    payload=asdict(quan),
                    vector=vector.tolist(),
                )
                for vector, quan in zip(
                    batch_vectors, batch_quans
                )
            ]
            
            self.client.upsert(
                collection_name=self.collection_name,
                points=points,
            )

    def search_data(self, query_vector: np.ndarray, limit: int, threshold: float, min_rating: float | None = None) -> list[SignedQuan]:
        if min_rating is None:
            query_filter = None
        else:
            query_filter = Filter(
                must=[
                    FieldCondition(
                        key=self.RATING_FIELD,
                        range=Range(gte=min_rating)
                    )
                ]
            )
        result = self.client.query_points(
            collection_name=self.collection_name,
            query=query_vector, 
            limit=limit, 
            score_threshold=threshold,
            query_filter=query_filter
        )
        return [SignedQuan(i.id, QdrantQuanDAO.__create_quan_from_payload(i.payload), i.score) for i in result.points] # pyright: ignore[reportArgumentType]
    
    def wipe(self):
        self.client.recreate_collection(
            collection_name=self.collection_name,
            vectors_config=VectorParams(size=self.embed_size, distance=Distance.COSINE), # размер вектора embed_size, метрика для определения схожести косинусная
        )

    def update_answer(self, point_id: str, quan : Quan):
        self.client.set_payload(
            collection_name=self.collection_name,
            payload=asdict(quan),
            points=[point_id]
        )

    def search_by_question(self, question : str) -> SignedQuan | None:
        results = self.client.scroll(
            collection_name=self.collection_name,
            scroll_filter=Filter(
                must=[
                    FieldCondition(
                        key=self.QUESTION_FIELD,
                        match=MatchValue(value=question)
                    )
                ]
            ),
            limit=1
        )
        points = results[0]
        if points:
            return SignedQuan(points[0].id, QdrantQuanDAO.__create_quan_from_payload(points[0].payload), 1) # pyright: ignore[reportArgumentType]
        else:
            return None

    def search_by_ids(self, ids : list[str]) -> list[SignedQuan]:
        results = self.client.retrieve(
            collection_name=self.collection_name,
            ids=ids,
            with_payload=True,
            with_vectors=False
        )
        return [SignedQuan(i.id, QdrantQuanDAO.__create_quan_from_payload(i.payload), 0) for i in results] # pyright: ignore[reportArgumentType]

    def remove_by_ids(self, ids : list[str]):
        self.client.delete(
            collection_name=self.collection_name,
            points_selector=PointIdsList(points=ids), # pyright: ignore[reportArgumentType]
            wait=True
        )