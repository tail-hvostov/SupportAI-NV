import ijson
from support_ai.dao.quan.structs import Quan
from support_ai.gitlab.issue_trial.issue_trial import (
    IssueTrial,
    IssueTrialOptions
)
from support_ai.gitlab.base_loader import (
    BaseGitlabLoader,
    GitlabLoaderException
)

class FileGitlabLoader(BaseGitlabLoader):
    input_file : str
    options : IssueTrialOptions

    def __init__(self, file_path : str, initial_quan_rating : float, options : IssueTrialOptions):
        super().__init__(initial_quan_rating)
        self.input_file = file_path
        self.options = options

    async def convert(self) -> list[Quan]:
        try:
            results = []

            with open(self.input_file, "rb") as in_f:
                trial = IssueTrial(self.options)
                for record in ijson.items(in_f, "item"):
                    if not IssueTrial.is_issue_automatic(record):
                        for item in trial.purify_issue(record):
                            results.append(self._create_quan_from_issue_trial_item(item))
            
            return results
        except Exception as e:
            raise GitlabLoaderException(str(e))