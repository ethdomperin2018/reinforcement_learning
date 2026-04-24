from miniwob.instance import MiniWoBInstance
import logging
import time

from get_chrome_driver import GetChromeDriver
# from webdriver_manager.chrome import ChromeDriverManager
from selenium import webdriver
from selenium.common.exceptions import TimeoutException
from selenium.webdriver.common.by import By
from selenium.webdriver.chrome.service import Service
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC

from webbrowser.web_state import WebState

from bs4 import BeautifulSoup


class WebInstance(MiniWoBInstance):
    def __init__(
            self,
            index,
            subdomain,
            seed,
            headless=False,
            base_url=None,
            cache_state=False,
            threading=True,
            reward_processor=None,
            wait_ms=0.0,
            block_on_reset=True,
            refresh_freq=0,
            initial_mode="train",
            # selenium_elements=[],
    ):
        self.selenium_elements = []
        """Starts a new Selenium WebDriver session.

                Args:
                    index (int): Instance index
                    subdomain (str): MiniWoB task name (e.g., "click-test")
                    seed (object): Random seed
                    headless (bool): Whether to render GUI
                    base_url (str): Base URL (default to localhost at port 8000)
                    cache_state (bool): Whether to cache and return the initial
                        state; only make sense if the task interface never changes
                    threading (bool): Whether to run this instance as a Thread
                    reward_processor (callable; optional): A function that takes
                        the metadata and return a reward (see miniwob.reward)
                    wait_ms (float): Pause the instance after each action for this
                        amount of time (in milliseconds).
                    block_on_reset (bool): On reset, block until the page loads.
                    refresh_freq (int): Every this number of episodes,
                        refresh the page at the beginning of the next episode.
                        Takes time but cleans up any lingering states and memory leaks.
                        *** Must specify `seeds` at each reset call.
                    initial_mode (str): Initial data mode (e.g., "train", "test")
                """
        super(WebInstance, self).__init__(index,
                                          subdomain,
                                          seed,
                                          headless,
                                          base_url,
                                          cache_state,
                                          threading,
                                          reward_processor,
                                          wait_ms,
                                          block_on_reset,
                                          refresh_freq,
                                          initial_mode,
                                          #    selenium_elements,
                                          )

    def extract_button_text(self, html_content):
        # Parse the HTML
        soup = BeautifulSoup(html_content, 'html.parser')

        # Find the button element
        button = soup.find('button')

        # Return the text inside the button
        return button.text.strip()

    def extract_placeholder(self, html, placeholder):
        # Parse the HTML
        soup = BeautifulSoup(html, 'html.parser')

        # Find the input element and extract the placeholder attribute's value
        input_element = soup.find('input', {'type': 'text'})
        placeholder_value = input_element[f'{placeholder}']
        return placeholder_value

    def write_to_file(self, filename, content):
        """
        Empties the file and writes the specified content to it.

        :param filename: Name of the file to write to.
        :param content: Content to write to the file.
        """
        i = 0
        with open(filename, 'w', encoding="utf-8") as file:
            for item in content:
                # file.write(str(item.get_attribute('outerHTML') + f'-- input element index = {i}'))
                file.write(item)
                file.write('\n')
                i = i + 1

    def create_driver(self):

        """Create a driver"""
        assert not hasattr(self, "driver"), "Instance {} already has a driver".format(
            self.index
        )

        # get_driver = GetChromeDriver()
        # get_driver.install()
        service = Service("D:\\work\\AI\\agile\\multi-RL-Agent-Approach-demo\\wob\\chromedriver.exe")
        options = webdriver.ChromeOptions()
        if self.headless:
            options.add_argument("headless")
            options.add_argument("disable-gpu")
            options.add_argument("no-sandbox")
        else:
            options.add_argument("app=" + self.url)
            # options.add_argument(
            #     f"window-size={self.window_width},{self.window_height}"
            # )
            # options.add_argument(
            #     "window-position={},{}".format(
            #         9000, 30 + self.index * (self.window_height + 30)
            #     )
            # )

        self.driver = webdriver.Chrome(service=service)
        self.driver.implicitly_wait(5)

        """
        # Maximize windows
        required_width = self.driver.execute_script(
            "return document.body.parentNode.scrollWidth"
        )
        required_height = self.driver.execute_script(
            "return document.body.parentNode.scrollHeight"
        )
        self.driver.set_window_size(required_width, required_height)
        """

        if self.headless:
            self.driver.get(self.url)
        # try:

        #     # WebDriverWait(self.driver, 10)

        #     WebDriverWait(self.driver, 5)
        #     reject_button = [button for button in self.driver.find_elements(By.TAG_NAME, 'button') if
        #                      'reject all' in button.text.lower()]
        #     reject_button = reject_button[0] if len(reject_button) else None

        #     if reject_button is not None:
        #         reject_button.click()

        # except TimeoutException as e:
        #     logging.error("Page did not load properly. Wrong MINIWOB_BASE_URL?")
        #     raise e
        # Seed the seed
        # TODO: Fix this seedrandom error. Commented for now
        # self.driver.execute_script("Math.seedrandom({});".format(self.init_seed))

    def reset(self, states, seed):
        """Forces stop and start this instance.
        Also sets states[i] to be the initial state
        (where i = self.index).

        Args:
            states (list)
            seed (object): Seed to set for the next episode
        """
        if self.refresh_freq:
            assert (
                    seed is not None
            ), "reset() must specify seed if refresh_freq is specified"
        i = self.index
        self.force_stop()
        self.begin_task(seed=seed)
        states[i], self.important_elements = self.get_state()
        if self.cache_state:
            self.initial_state = states[i]

    def get_buttons(self):
        return self.driver.find_elements(By.TAG_NAME, "button")

    def save_screenshot(self, path, element):
        if isinstance(element, str):
            element = self.driver.find_elements(By.TAG_NAME, element)[0]
        snapshot = element.screenshot_as_png
        with open(path, 'wb') as f:
            f.write(snapshot)

    def get_state(self):
        """Get the current state.

        Returns:
            MiniWoBState
        """
        input_elements = self.driver.find_elements(By.TAG_NAME, "input")
        span_elements = self.driver.find_elements(By.TAG_NAME, "span")
        button_elements = self.driver.find_elements(By.TAG_NAME, "button")
        li_elements = [x for x in self.driver.find_elements(By.TAG_NAME, "li") if len(x.text)][:5]

        important_elements = []
        selenium_elements = []
        i = 0
        # Extract and print the placeholders
        for element in input_elements:
            try:
                # element.click()
                input_element = element.get_attribute('outerHTML') + f'-- input element index = {i}'
                # print(element.get_attribute('outerHTML') + f'-- input element index = {i}')
                try:
                    input_element = self.extract_placeholder(input_element, 'placeholder')
                except:
                    input_element = self.extract_placeholder(input_element, 'value')

                if input_element != '':
                    important_elements.append(
                        '''<input type="text"''' + input_element + '</input>' + f'-- input element index = {i}')
                    selenium_elements.append(element)
                    i = i + 1
            except:
                pass

        # for element in button_elements:
        #     try:
        #         button_element = element.get_attribute('outerHTML') + f'-- input element index = {i}'
        #         try:
        #             button_element = self.extract_button_text(button_element)
        #             # print('button is', button_element)
        #             if button_element != '':
        #                 button_element = '<button> ' + button_element + '</button' + f'-- input element index = {i}'
        #                 important_elements.append(button_element)
        #         except:
        #             important_elements.append(button_element)
        #         selenium_elements.append(element)
        #         i=i+1
        #     except:
        #         pass

        for element in li_elements:
            try:
                li_element = element.text + f'-- input element index = {i}'
                try:
                    li_element = li_element.strip().replace("\n", " ")
                    # print('button is', button_element)
                    li_element = '<li> ' + li_element + '</li' + f'-- input element index = {i}'
                    important_elements.append(li_element)
                except:
                    important_elements.append(li_element)
                selenium_elements.append(element)
                i = i + 1
            except:
                pass

        for element in span_elements:
            try:
                span_element = element.text + f'-- input element index = {i}'
                try:
                    span_element = span_element.strip().replace("\n", " ")
                    # print('button is', button_element)
                    span_element = '<span> ' + span_element + '</span' + f'-- input element index = {i}'
                    important_elements.append(span_element)
                except:
                    important_elements.append(span_element)
                selenium_elements.append(element)
                i = i + 1
            except:
                pass

        html_body = '\n'.join(important_elements)
        # html_body = self.driver.find_element(By.ID, "yDmH0d").get_attribute("outerHTML")

        print('----------------------')
        print(html_body)
        print('----------------------')

        state = WebState(html_body)

        self.selenium_elements = selenium_elements

        return state, important_elements

    def selenium(self):
        return self.selenium_elements

    def force_stop(self):
        """Force stop the task and go back to the sync screen."""
        self.driver.get(self.url)

    def begin_task(self, seed=None):
        """Start the task. Only available when done is True.
        The sync screen will disappear and the countdown timer will start.

        Args:
            seed: New seed to set for the next episode
        """
        self.num_episodes += 1
        if self.refresh_freq and self.num_episodes % self.refresh_freq == 0:
            self.driver.get(self.url)

        time.sleep(self.wait_ms / 1000.0)
        self.start_time = time.time()

    def step(self, action, states, rewards, dones, info_n):
        """Applies an action on this instance.
        Also sets states[i], rewards[i], dones[i], and info['n'][i]
        (where i = self.index).

        Args:
            action (MiniWoBAction)
            states (list)
            rewards (list)
            dones (list)
            info_n (list)
        """
        i = self.index
        try:
            self.perform(action)
            action_fail = False
        except:
            action_fail = True

        metadata = self.get_metadata()
        rewards[i] = self.reward_processor(metadata)
        dones[i] = metadata["done"]
        # if not metadata['done']:
        #     # if not self.cache_state:
        #     #     states[i], _ = self.get_state()
        #     # else:
        #     states[i] = self.initial_state
        metadata["elapsed"] = max(0.0, time.time() - self.start_time)
        metadata["action_fail"] = action_fail
        info_n[i] = metadata

    ################################
    # Primitive actions

    SYNC_SCREEN_ID = "sync-task-cover"
    RESET_BLOCK_SLEEP_TIME = 0.05  # 50ms
    RESET_BLOCK_MAX_ATTEMPT = 20  # up to 1s

    def get_metadata(self):
        """Get other metadata.

        Returns:
            dict with the following keys:
            - done (bool)
            - env_reward (float; only well-defined when done is True):
                Environment-defined reward, possibly scaled by time
            - raw_reward (float; only well-defined when done is True):
                Environment-defined reward, NOT scaled by time
            - reason (any): reason for giving the reward (for debugging);
                will likely be None if done is False
        """
        # TODO: Add logic if instance in ready state
        return {
            "done": False,
            "env_reward": 1.0,
            "raw_reward": 1.0,
            "reason": 'Empty',
        }
