from .base_quan_linker import BaseQuanLinker

class FullQuanLinker(BaseQuanLinker):

    def should_continue_message_processing(self, collected_count : int) -> bool:
        return True