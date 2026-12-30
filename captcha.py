from patchright.sync_api import sync_playwright
from pypasser.captcha import recaptcha
import requests
import time

class SolveCaptcha:
    def __init__(self, login_url: str):
        self.login_url = login_url
        self.browser = None
        self.context = None
        self.page = None
        self.session_data = {}
        self.csrf_token = ""
        self.user_agent = ""

    def solve_captcha(self) -> str:
        with sync_playwright() as pw:
            self.browser = pw.chromium.launch(headless=False)
            self.context = self.browser.new_context()
            self.page = self.context.new_page()

            try:
                self.page.goto(self.login_url, wait_until="domcontentloaded")

                csrf_input = self.page.query_selector('input[name="ci_csrf_token"]')
                self.csrf_token = csrf_input.get_attribute("value") if csrf_input else ""



                result = recaptcha.v2.solve(self.page)
                if not result.is_solved:
                    raise RuntimeError("Failed to solve the CAPTCHA")

                self.session_data = {
                    "user_agent" : self.page.evaluate("navigator.userAgent"),
                    "cookies" : self.context.cookies()
                }
                return result.response_token
            finally:
                if self.browser:
                    self.browser.close()
                self.page = None
                self.context = None
                self.browser = None

    def transfer_session(self):
        return self.session_data["user_agent"]

    def transfer_cookies(self):
        return self.session_data["cookies"]


if __name__ == "__main__":
    solver = SolveCaptcha("https://sferp.sandipuniversity.com/login")
    token = solver.solve_captcha()
    print(token)