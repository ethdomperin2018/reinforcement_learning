import os
import time
from typing import List, Tuple, Dict
import gym.spaces
from selenium.webdriver.common.by import By
from selenium.webdriver.common.keys import Keys
import sys

from miniwob.environment import MiniWoBEnvironment
from miniwob.action import (
    MiniWoBType,
    MiniWoBElementClickId,
    MiniWoBElementClickXpath,
    MiniWoBElementClickOption,
    MiniWoBMoveXpath,
)
from miniwob import MINIWOB_DIR, EXTRA_HTML_TASKS
from miniwob.live_action import WebElementClick, WebType


class WebBrowserEnv(gym.Env):
    def __init__(
            self,
            subdomain: str,
            headless: bool = False,
    ):
        self.selenium_elements = []
        self._env = MiniWoBEnvironment(subdomain)
        self.headless = headless
        self.task = None
        self.element_idx = None
        if self._env.subdomain not in [
            "click-collapsible-2",
            "click-tab-2",
            "click-tab-2-hard",
        ]:
            self._env.configure(
                num_instances=1,
                headless=self.headless,
                base_url=f"file://{MINIWOB_DIR}",
                seeds=[0],
                wait_ms=1000.0,
                refresh_freq=1,
            )
            time.sleep(6)

    def reset(
            self,
            seed: int = 0,
            record_screenshots: bool = False,
    ) -> str:
        """Forces stop and start all instances.

        Args:
            seed (int): Random seed to set the instance;
            record_screenshots (bool): Whether to record screenshots of the states.
        Returns:
            obs (str): The HTML of the initial state.
        """

        states, self.selenium_elements = self._env.reset(seeds=[seed], record_screenshots=record_screenshots)
        assert len(states) == 1
        # selenium_elements = instance.selenium_elements
        # selenium_elements = instance.selenium()
        print("selenium elements-------------------------------------")
        print(len(self.selenium_elements))
        # print(self.selenium_elements)
        obs = self.state2html(states)

        return obs

    def step(
            self,
            instruction: str,
    ) -> Tuple[str, int, bool, Dict]:
        """Converts the instruction into an action and calls the super step method."""
        instruction = instruction.split(" ")
        inst_type = instruction[0]
        inst_type = inst_type.lower()

        print('inst_type: ', inst_type)
        print('instruction: ', instruction)

        if inst_type == "click":
            self.element_idx = int(instruction[-1])
            print(self.element_idx)
            action = WebElementClick(element=self.selenium_elements[self.element_idx], id_=self.element_idx)
        elif inst_type == "type":
            characters = " ".join(instruction[1:])
            if self._env.subdomain == "book-flight":
                parts = characters.split("\\'")
                parts = [part.replace('"', "").replace("'", "") for part in parts]
                characters = "'".join(parts)
            else:
                characters = characters.replace('"', "").replace("'", "")
            action = WebType(characters)
        # elif inst_type == "clickid":
        #     element_id = " ".join(instruction[1:])
        #     action = MiniWoBElementClickId(element_id)
        elif inst_type == "press":
            key_type = instruction[1].lower()
            if key_type == "enter":
                action = WebType(Keys.ENTER)
            elif key_type == "space":
                action = WebType(" ")
            elif key_type == "tab":
                action = WebType(Keys.TAB)
            # elif key_type == "arrowleft":
            #     action = MiniWoBType(Keys.LEFT)
        #     elif key_type == "arrowright":
        #         action = MiniWoBType(Keys.RIGHT)
        #     elif key_type == "backspace":
        #         action = MiniWoBType(Keys.BACKSPACE)
        #     elif key_type == "arrowup":
        #         action = MiniWoBType(Keys.UP)
        #     elif key_type == "arrowdown":
        #         action = MiniWoBType(Keys.DOWN)
        #     elif key_type in ["command+a", "command+c", "command+v"]:
        #         action = MiniWoBType(key_type)
        #     else:
        #         raise ValueError("Invalid instruction")
        # elif inst_type == "movemouse":
        #     xpath = " ".join(instruction[1:])
        #     action = MiniWoBMoveXpath(xpath)
        # elif inst_type == "clickxpath":
        #     xpath = " ".join(instruction[1:])
        #     action = MiniWoBElementClickXpath(xpath)
        # elif inst_type == "clickoption":
        #     xpath = " ".join(instruction[1:])
        #     action = MiniWoBElementClickOption(xpath)
        # else:
        #     raise ValueError("Invalid instruction")

        states, rewards, dones, infos = self._env.step([action])
        time.sleep(1)
        obs = self.state2html(states)

        return obs, rewards[0], dones[0], infos["n"][0]

    def get_new_state(self):
        state, _ = self._env.instances[0].get_state()
        self.selenium_elements = self._env.instances[0].selenium()
        return self.state2html([state])

    def expand_and_save(self, dump_path, save_screenshots=True, filter='flight details'):
        if save_screenshots:
            file_name = 'flight_screenshot'
            self.save_screenshot(dump_path, file_name+'_overview.png', 'body')
            time.sleep(1)
        for idx, x in enumerate(self._env.instances[0].get_buttons()):
            if filter in x.accessible_name.lower():
                try:
                    x.click()
                    if save_screenshots:
                        time.sleep(1)
                        self.save_screenshot(dump_path, file_name + '_details_{}_.png'.format(idx), 'body')
                        x.click()
                except Exception as e:
                    pass

    def save_screenshot(self, path, file_name='flight_screenshot.png', part_of_html='body'):
        self._env.instances[0].save_screenshot(os.path.join(path, file_name), part_of_html)

    def save_final_info(self, dump_path, task, agent, part_of_html='body'):
        url_text = self.get_share_url()
        self.expand_and_save(dump_path)
        self.expand_and_save(dump_path, save_screenshots=False)
        # self.save_screenshot(dump_path, part_of_html)
        raw_text = self._env.instances[0].driver.find_element(By.TAG_NAME, 'body').text
        output_template = open("output_template.txt", "r")
        output_template = output_template.read()
        prompt = ("Give the following query by user :\n{}\n"
                  "The following are the results extracted :\n{}\n"
                  "The following is the Template for how the output data should be presented:\n{}\n"
                  "add this url on the top of the Template:\n{}\nFilter all of the information in the format mentioned in the Template file."
                  ).format(task, raw_text, output_template,url_text)
        formatted_details = agent.llm(prompt)
        with open(os.path.join(dump_path, 'flight_details_raw.txt'), 'w', encoding = 'utf-8') as f:
            f.write(raw_text)

        with open(os.path.join(dump_path, 'flight_details_processed.txt'), 'w', encoding = 'utf-8') as f:
            f.write(formatted_details)

    def get_task(self):
        return self.task
    def get_share_url(self):
        share_url_btn = self._env.instances[0].driver.find_elements(By.CLASS_NAME,value="VfPpkd-LgbsSe.VfPpkd-LgbsSe-OWXEXe-INsAgc.VfPpkd-LgbsSe-OWXEXe-Bz112c-M1Soyc.VfPpkd-LgbsSe-OWXEXe-dgl2Hf.Rj2Mlf.OLiIxf.PDpWxe.LQeN7.my6Xrf.wJjnG.dA7Fcf.sPa4Hc.mNsAcd")[0]
        share_url_btn.click()
        time.sleep(2)
        self._env.instances[0].driver.switch_to.window(
        self._env.instances[0].driver.window_handles[-1])  # shifts to the new pop up
        Share_flight_url = self._env.instances[0].driver.find_element(By.CSS_SELECTOR,value="input.JRPp2").get_attribute('value')
        # closing popup
        self._env.instances[0].driver.find_elements(By.CLASS_NAME,value='VfPpkd-Bz112c-LgbsSe.yHy1rc.eT1oJ.mN1ivc.evEd9e.Mmvlkd')[0].click()
        self._env.instances[0].driver.switch_to.window(self._env.instances[0].driver.window_handles[0])  # shifting to the old window
        return Share_flight_url

    def close(self):
        self._env.close()

    def state2html(self, states: List) -> str:
        if states[0] is not None:
            obs = states[0].html_body
        else:
            obs = None

        return obs
