from qdrant_client import QdrantClient, models
from qdrant_client.models import VectorParams, Distance, Filter, FieldCondition, Range
import numpy as np
import uuid
from config import settings
from pydantic import BaseModel
from structs.quan import Quan
from structs.db_quan import DbQuan
from dataclasses import asdict
from datetime import date

class DatabaseClientConfig(BaseModel):
    host : str = "localhost"
    port : int = 6333
    collection : str

def create_quan_from_payload(payload : dict) -> Quan:
    result = Quan(**payload)
    #Из БД прилетает как строка.
    result.rating_updated = date.fromisoformat(result.rating_updated) # pyright: ignore[reportArgumentType]
    return result

class DatabaseClient:
    client : QdrantClient
    embed_size : int
    collection_name : str
    QUESTION_FIELD : str = "question"
    RATING_FIELD : str = "rating"
    BATCH_SIZE = 1500

    def __init__(self, embed_size : int):
        """
        Класс векторной базы данных (Qdrant)
        Размер векторов embed_size токенов, метрика для нахождения схожих векторов - косинусное сходство.
        """
        config = DatabaseClientConfig.model_validate(settings.get("qdrant") or {})

        self.collection_name = config.collection
        self.client = QdrantClient(host=config.host, port=config.port)
        self.embed_size = embed_size
        if not self.client.collection_exists(self.collection_name):
            self.client.create_collection(
                collection_name=self.collection_name,
                vectors_config=VectorParams(size=self.embed_size, distance=Distance.COSINE),
            )
            #Индекс для поиска конкретного вопроса
            self.client.create_payload_index(
                collection_name=self.collection_name,
                field_name=self.QUESTION_FIELD,
                field_schema=models.PayloadSchemaType.KEYWORD
            )
        

    def add_data(self, vectors: np.ndarray, quans: np.ndarray):
        """
        Метод добавления вопрос-ответа в Qdrant.
        vectors - векторы в формате массива numpy
        quans - вопросы-ответы в формате массива numpy
        """
        total = len(vectors)
        
        for start in range(0, total, self.BATCH_SIZE):
            end = min(start + self.BATCH_SIZE, total)
            
            # Берём срез массивов
            batch_vectors = vectors[start:end]
            batch_quans = quans[start:end]
            
            points = [
                models.PointStruct(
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

    def search_data(self, query_vector: list, limit: int, threshold: float, min_rating: float | None = None) -> list[DbQuan]:
        """
        Метод поиска похожих вопросов в Qdrant (в пространстве на основе косинусного сходства)
        query_vector - вектор вопроса в формате массива numpy
        limit - топ вопросов по поиску (ближе всего лежат к задаваемому вопросу)
        threshold - порог, по которому идет поиск, выше определенного значения

        Возвращает вызов метода по поиску схожих векторов (вопросов)
        """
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
        return [DbQuan(i.id, create_quan_from_payload(i.payload), i.score) for i in result.points] # pyright: ignore[reportArgumentType]
    
    def wipe(self):
        """
        Метод очистки векторной базы данных (Qdrant).
        """
        self.client.recreate_collection(
            collection_name=self.collection_name,
            vectors_config=VectorParams(size=self.embed_size, distance=Distance.COSINE), # размер вектора embed_size, метрика для определения схожести косинусная
        )

    def update_answer(self, point_id: str, quan : Quan):
        """
        Обновляет вопрос-ответ в базе данных.
        point_id - id вопрос-ответа в Qdrant
        old_question - старый вопрос
        new_answer - новый ответ на старый вопрос
        """
        self.client.set_payload(
            collection_name=self.collection_name,
            payload=asdict(quan),
            points=[point_id]
        )

    def search_by_question(self, question : str) -> DbQuan | None:
        """
        Выполняет поиск вектора по полю question.
        Ищет полное соответствие.

        Возвращает DbQuan или None.
        """
        results = self.client.scroll(
            collection_name=self.collection_name,
            scroll_filter=models.Filter(
                must=[
                    models.FieldCondition(
                        key=self.QUESTION_FIELD,
                        match=models.MatchValue(value=question)
                    )
                ]
            ),
            limit=1
        )
        points = results[0]
        if points:
            return DbQuan(points[0].id, create_quan_from_payload(points[0].payload), 1) # pyright: ignore[reportArgumentType]
        else:
            return None

    def search_by_ids(self, ids : list[str]) -> list[DbQuan]:
        results = self.client.retrieve(
            collection_name=self.collection_name,
            ids=ids,
            with_payload=True,
            with_vectors=False
        )
        return [DbQuan(i.id, create_quan_from_payload(i.payload), 0) for i in results] # pyright: ignore[reportArgumentType]

    def remove_by_ids(self, ids : list[str]):
        self.client.delete(
            collection_name=self.collection_name,
            points_selector=models.PointIdsList(points=ids), # pyright: ignore[reportArgumentType]
            wait=True
        )