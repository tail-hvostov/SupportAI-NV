from abc import ABC, abstractmethod
from dao.quan.structs import Quan
from gitlab.issue_trial.issue_trial import IssueTrialOptions # type: ignore
from gitlab.issue_trial.constants import (
    QUAN_ANSWER,
    QUAN_QUESTION,
    QUAN_CREATED_AT
)
import datetime

class GitlabLoaderException(Exception):
    def __init__(self, message : str):
        self.message = message

class BaseGitlabLoader(ABC):
    initial_quan_rating : float
    
    def __init__(self, initial_quan_rating : float):
        self.initial_quan_rating = initial_quan_rating

    @abstractmethod
    async def convert(self) -> list[Quan]:
        """
        Метод для запуска конвертации.
        Может выбрасывать GitlabLoaderException.
        """
    
    def _create_quan_from_issue_trial_item(self, item : dict) -> Quan:
        return Quan(item[QUAN_QUESTION], item[QUAN_ANSWER], self.initial_quan_rating,
                     datetime.datetime.fromisoformat(item[QUAN_CREATED_AT]).date())