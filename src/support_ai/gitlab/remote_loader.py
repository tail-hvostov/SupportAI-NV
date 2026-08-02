import asyncio
from typing import Any, Coroutine
import aiohttp
from support_ai.dao.quan.structs import Quan
from support_ai.gitlab.issue_trial.issue_trial import (
    IssueTrial,
    IssueTrialOptions
)
from support_ai.gitlab.base_loader import (
    BaseGitlabLoader,
    GitlabLoaderException
)

class RemoteGitlabLoader(BaseGitlabLoader):
    token : str
    gitlab_url : str
    semaphore : asyncio.Semaphore
    session : aiohttp.ClientSession
    issue_counter : int
    options : IssueTrialOptions

    TARGET_LABELS = ["Service Desk"]
    CONCURRENT_REQUESTS = 100

    @staticmethod
    def serialize_notes(notes):
        return [
            {
                "id": n["id"],
                "author": (
                    n.get("author", {})
                    .get("username")
                ),
                "created_at": n["created_at"],
                "body": n["body"],
                "system": n.get("system", False),
                "confidential": n.get("confidential", True)
            }
            for n in notes
        ]

    def __init__(self, url : str, token : str, initial_quan_rating : float, options : IssueTrialOptions):
        super().__init__(initial_quan_rating)
        self.gitlab_url = url
        self.token = token
        self.issue_counter = 0
        self.options = options

    async def __purify_issue_async(self, trial : IssueTrial, task : Coroutine[Any, Any, dict | None]) -> list | None:
        record = await task
        if record is None:
            result = None
        else:
            result = trial.purify_issue(record)
        self.issue_counter += 1
        if self.issue_counter % 1000 == 0:
            print(f"Обработано {self.issue_counter} обсуждений")
        return result

    async def __get_all_pages(self, url, params=None):
        params = params or {}

        result = []
        page = 1

        while True:
            request_params = dict(params)
            request_params["page"] = page
            request_params["per_page"] = 100

            async with self.session.get(url, params=request_params) as response:
                response.raise_for_status()

                data = await response.json()

                if not data:
                    break

                result.extend(data)
                page += 1

        return result

    async def __get_issues_by_label(self, label):
        return await self.__get_all_pages(
            f"{self.gitlab_url}/api/v4/issues",
            {
                "scope": "all",
                "state": "all",
                "labels": label
            }
        )
    
    async def __get_issue_notes(self, project_id, iid):
        return await self.__get_all_pages(
            f"{self.gitlab_url}/api/v4/projects/{project_id}/issues/{iid}/notes",
            {
                "activity_filter": "only_comments"
            }
        )

    async def __load_issue(self, issue):
        async with self.semaphore:
            try:
                result = {
                    "id": issue["id"],
                    "iid": issue["iid"],

                    "project_id":
                        issue["project_id"],

                    "project":
                        issue.get("references", {}).get("full"),

                    "title":
                        issue["title"],

                    "description":
                        issue.get("description"),

                    "state":
                        issue["state"],

                    "labels":
                        issue.get("labels", []),

                    "author":
                        issue.get("author", {}).get("username"),

                    "created_at":
                        issue["created_at"],

                    "updated_at":
                        issue["updated_at"],

                    "web_url":
                        issue.get("web_url")
                }

                if IssueTrial.is_issue_automatic(result):
                    return None

                notes = await self.__get_issue_notes(
                    issue["project_id"],
                    issue["iid"]
                )
                result["comments"] = RemoteGitlabLoader.serialize_notes(notes)
                return result

            except Exception:
                return None
    
    async def __unsafe_convert(self) -> list[Quan]:
        """
        Загружает данные из Gitlab и возвращает массив NumPy, состоящий из Quan-структур.
        Иногда выбрасывает aiohttp.client_exceptions.ClientError
        """
        headers = {"PRIVATE-TOKEN": self.token}
        connector = aiohttp.TCPConnector(limit=self.CONCURRENT_REQUESTS)
        timeout = aiohttp.ClientTimeout(total=600)

        async with aiohttp.ClientSession(
            headers=headers,
            connector=connector,
            timeout=timeout
        ) as session:

            self.session = session

            issue_lists = await asyncio.gather(
                *[
                    self.__get_issues_by_label(label)
                    for label in self.TARGET_LABELS
                ]
            )

            unique = {}

            for issues in issue_lists:
                for issue in issues:
                    unique[issue["id"]] = issue

            issues = list(unique.values())

            print(f"Найдено {len(issues)} обсуждений")

            self.semaphore = asyncio.Semaphore(self.CONCURRENT_REQUESTS)
            trial = IssueTrial(self.options)

            tasks = [
                self.__purify_issue_async(trial, self.__load_issue(issue))
                for issue in issues
            ]

            results = await asyncio.gather(*tasks)

            results = [
                self._create_quan_from_issue_trial_item(item)
                for sublist in results
                if sublist is not None
                for item in sublist
            ]
            return results
    
    async def convert(self) -> list[Quan]:
        try:
            return await self.__unsafe_convert()
        except Exception as e:
            raise GitlabLoaderException(str(e))