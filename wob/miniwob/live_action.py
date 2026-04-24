from miniwob.action import MiniWoBAction
from selenium.webdriver import ActionChains, Keys


class WebType(MiniWoBAction):
    """An action that sends keystrokes to the focused element.

    This is done via Selenium.

    Args:
        text (str or list[str]): Things to type.
            Non-printable characters defined in
            selenium.webdriver.common.keys.Keys can also be used to send
            special keys (arrows, backspace, etc.)
    """

    def __init__(self, text: str):
        self._text = text

    def __call__(self, driver):
        chain = ActionChains(driver)
        if self._text.startswith("command"):
            key = self._text.split("+")[1]
            chain.key_down(Keys.COMMAND).send_keys(key).perform()
        else:
            chain.send_keys(self._text).perform()


class WebElementClick(MiniWoBAction):
    """An action that clicks on a DOM element regardless of its position
    or visibility.

    This is done via a JavaScript call.

    Args:
        element: One of the following:
            - the DOMElement object to click
            - ref (int) of the DOMElement object to click
        fail_hard (bool): If True, throw an error when the click cannot
            be successfully performed
    """

    def __init__(self, element, id_):
        self.id = id_
        self.element = element
        super(MiniWoBAction, self).__init__()

    def __call__(self, driver):
        chain = ActionChains(driver)
        chain.move_to_element(self.element).perform()
        self.element.click()

    def __str__(self):
        return "click(id = {})".format(self.id)

    __repr__ = __str__

    def __eq__(self, other):
        """Compare based on element refs."""
        if not isinstance(other, WebElementClick):
            return False
        return (self.ref, self._fail_hard) == (other.ref, other._fail_hard)

    def __hash__(self):
        return hash((self.__class__.__name__, self.ref, self._fail_hard))

    def to_dict(self):
        return {
            "type": "ElementClickId",
            "element": self.element.accessible_name,
        }
