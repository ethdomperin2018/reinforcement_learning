import re


class WebState(object):
    """MiniWoB state.

    Warning: The return types might be changed in the future!!!
    """

    # Task dimensions
    HEIGHT = ROWS = 210
    WIDTH = COLS = 160
    PROMPT_HEIGHT = PROMPT_ROWS = 50

    def __init__(self, html_body):
        """Initialize a LiveState.

        Args:
            html_search_box (unicode)
        """
        self._html_body = html_body

    @property
    def html_body(self):
        """Task utterance.

        Returns:
            unicode
        """
        return self._html_body
