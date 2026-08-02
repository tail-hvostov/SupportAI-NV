import numpy as np
from sklearn.cluster import DBSCAN
from sklearn.metrics.pairwise import cosine_similarity
from support_ai.dao.quan.structs import Quan

def compress_quans(vecs: np.ndarray, quans: list[Quan], threshold: float) -> tuple[np.ndarray, list[Quan]]:
    """
    Функция для сжатия наборов вопросов-ответов с помощью DBSCAN.
    """
    if len(vecs) == 0:
        return vecs, quans

    # DBSCAN использует расстояние, поэтому инвертируем порог сходства
    # eps=0.15 означает, что точки ближе чем 0.15 по косинусному расстоянию попадут в один кластер
    eps = 1.0 - threshold 
    
    # min_samples=2 означает, что для создания кластера нужно минимум 2 точки (т.е. дубликат)
    clustering = DBSCAN(eps=eps, min_samples=2, metric='cosine').fit(vecs)
    labels = clustering.labels_

    unique_indices = []
    # Проходим по всем найденным кластерам и шуму
    unique_labels = set(labels)
    for label in unique_labels:
        # Индексы точек, попавших в текущий кластер (или шум)
        cluster_indices = np.where(labels == label)[0]
        
        if label == -1:
            # Шум (outliers) — это уникальные вопросы, которые ни к чему не примкнули.
            # Оставляем их все.
            unique_indices.extend(cluster_indices.tolist())
        else:
            # Кластер дубликатов. Нужно выбрать одного "лидера".
            cluster_vecs = vecs[cluster_indices]
            
            # Считаем центроид (средний вектор) кластера
            centroid = np.mean(cluster_vecs, axis=0)
            
            # Находим вопрос, который ближе всего к центроиду (наиболее репрезентативный)
            similarities = cosine_similarity(cluster_vecs, centroid.reshape(1, -1)).flatten()
            best_local_idx = np.argmax(similarities)
            
            # Добавляем в итоговый список только индекс лидера
            unique_indices.append(cluster_indices[best_local_idx])

    # Сортируем индексы, чтобы сохранить исходный порядок вопросов
    unique_indices.sort()

    # Формируем сжатые массивы
    compressed_vecs = vecs[unique_indices]
    compressed_quans = [quans[i] for i in unique_indices]

    return compressed_vecs, compressed_quans