from .base_quan_linker import BaseQuanLinker

class OnlyFirstQuanLinker(BaseQuanLinker):

    def should_continue_message_processing(self, collected_count : int) -> bool:
        return collected_count == 0