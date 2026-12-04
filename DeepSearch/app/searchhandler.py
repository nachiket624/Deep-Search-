import logging
from Modules.Search.searchtxt import serach_text

logger = logging.getLogger(__name__)


class MenuOption:
    def __init__(self,name,shortcut=None):
        self.name = name
        self.shortcut = shortcut
    
    def execute(self):
        logger.info("Executing %s", self.name)

def textbase(text=None)-> list:
    return serach_text(text)