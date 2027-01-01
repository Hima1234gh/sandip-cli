import os
import requests
from bs4 import BeautifulSoup
import re
from playwright.sync_api import sync_playwright
from .captcha import SolveCaptcha
from .getotp import OTPReader

BASE_URL = "https://sferp.sandipuniversity.com"
LOGIN_URL = f"{BASE_URL}/login"
OTP_PAGE_URL = f"{BASE_URL}/login/otp_login"
OTP_SUBMIT_URL = f"{BASE_URL}/login/otp_login_submit"
OTP_VERIFY_URL = f"{BASE_URL}/login/otp_login_verify"
HOME_URL = f"{BASE_URL}/home"
ASSIGNMENT_URL = f"{BASE_URL}/Student_assignments"
ATTENDANCE_URL = f"{BASE_URL}/attendance/studentview"
ATTENDANCE_PDF_URL = f"{BASE_URL}/attendance/studentview_pdf"

SIGNIN_USERNAME = os.environ["SIGNIN_USERNAME"]
SIGNIN_PASSWORD = os.environ["ERP_PASSWORD"]
EMAIL = os.environ["EMAIL_ID"]

class Login():
    def __init__(self):
        self.session = None
        self.cookies = None
        self.token : str = None
        self.solver = None
        self.otp : str = None
        self.assignments = []
        self.pending_assignment = []
        self.submitted_assignment = []


    def load_session(self) -> None:
        """Loads the session for the login. Call befor the do_login()"""

        self.solver = SolveCaptcha(LOGIN_URL)
        self.token = self.solver.solve_captcha()
        self.session = requests.Session()

        self.session.headers.update({
            "User-Agent" : self.solver.transfer_session()
        })

        for cookie in self.solver.transfer_cookies():
            self.session.cookies.set(
                name=cookie["name"],
                value=cookie["value"],
                domain=cookie["domain"],
                path=cookie["path"]
            )
        

    def do_login(self) -> int :
        """Login to the ERP using the credientials.
        Returns the login API status code"""

        #GET /lgin (ensures inital cookies and CSRF are not already populated)
        login_page_resp = self.session.get(LOGIN_URL, allow_redirects=False)
        login_page_resp.raise_for_status()

        csrf_token = self.solver.csrf_token

        #POST request on /login to request for login using the Username and Password
        login_resp = self.session.post(
            LOGIN_URL,
            data={
                "uttype": "student",
                "signin_username": SIGNIN_USERNAME,
                "signin_password": SIGNIN_PASSWORD,
                "g-recaptcha-response": self.token,
                "ci_csrf_token": csrf_token,
                "submit": "Signing In..."
            }
        )

        if login_resp.status_code in (301, 302, 303):
            self.session.get(
                requests.compat.urljoin(BASE_URL, login_resp.headers["Location"]),
                allow_redirects=True
            )

        # Return the login status code to verify the login
        return login_resp.status_code    

    def request_otp(self) -> int:
        """Requests the OTP.
        Returns the Request page status code"""

        with OTPReader() as reader :
            reader.mark()
            submit_otp_resp = self.session.post(
                OTP_SUBMIT_URL,
                data= {
                    "signin_username" : SIGNIN_USERNAME,
                    "roles_id" : "4",
                    "login_method" : "email",
                    "otp" : "Sending OTP..." 
                },
                allow_redirects=False
            )

            self.otp = reader.wait_for_otp()

            if self.otp : 
                print("OTP found : " , self.otp)

        # Return the Submit otp response to verify is OTP is sent or not  
        return submit_otp_resp.status_code

    def verify_otp(self) -> int:
        """Verify the OTP.
        Returns the Verify otp status code"""
        verify_otp_resp = self.session.post(
            OTP_VERIFY_URL,
            data={       	
                "otp"	: self.otp,
                "mobile_no"	: EMAIL,
                "username"	: SIGNIN_USERNAME,
                "roles_id" : "4",
                "ci_csrf_token" : "",
                "votp" : "Verifying...",
            },
            allow_redirects= False
        ) 

        # Return the varify otp response to verify if OTP is verified or not
        return verify_otp_resp.status_code


    def home(self) -> str :
        """Loads the Homde page to fetch more details from the website"""

        home_page = self.session.get(
            HOME_URL,
            allow_redirects=False
        )


    def assignment(self):
        """Loads the assignment page with all subjects."""

        assignment_page = self.session.get(
            ASSIGNMENT_URL,
            allow_redirects=False
        )

        soup = BeautifulSoup(assignment_page.content, "html.parser")

        self.assignments = []

        for i,card in enumerate(soup.select(".as-card"), start = 1):
            subject = card.select_one(".as-sub").get_text()
            title = card.select_one("h4").get_text()
            link_tag = card.select_one(".as-foot a")
            link = link_tag.get("href", "") if link_tag else ""
            status = card.select_one(".as-badge").get_text()
            due_date = card.get("data-due", "")

            chips = [c.get_text(strip=True) for c in card.select(".as-chip")]

            self.assignments.append({
                "sr_no" : i,
                "subject" : subject,
                "title" : title,
                "status" : status,
                "due-date" : due_date,
                "link" : link,
                "details" : chips,
            })

        self.pending_assignment = [subject for subject in self.assignments if subject["status"].strip().lower() == "pending"]
        self.submitted_assignment = [subject for subject in self.assignments if subject["status"].strip().lower() == "submitted"]


    def subject_assignment(self, link : str):
        """Loads the inidvidual assignment of the subject with question"""
        subject_assignment_resp = self.session.get(
            link,
            allow_redirects=True
        )

        soup = BeautifulSoup(subject_assignment_resp.content, "html.parser")

        questions = [
            q.get_text(" ",strip = True) for q in soup.select(".av-card-body .av-q")
        ]

        for ques in questions :
            index = questions.index(ques)
            questions[index] = " ".join(re.findall(r"\b(?!(?:marks)\b)[A-Za-z]+", ques))

        return questions

    def attendance(self) :
        """Loads the attendance page."""

        attendance_page = self.session.get(
            ATTENDANCE_URL,
            allow_redirects=False
        )

        soup = BeautifulSoup(attendance_page.content, "html.parser")

        result = []

        for card in soup.select(".sat-sub") :
            h5 = card.select_one("h5")
            badge = h5.select_one(".sat-badge")
            sub_type = badge.get_text(strip=True) if badge else ""
            if badge:
                badge.decompose() # Decomposes the badge class with all its children tags
            subject =  h5.get_text(strip=True)
            code = card.select_one("code").get_text(strip=True)
            pct = card.select_one(".sat-pct").get_text(strip=True)
            result.append({
                    "subject" : subject,
                    "code" : code,
                    "percentage" : pct
                })

        return result

    def download_attendance(self) :
        attendance_pdf_resp = self.session.get(
            ATTENDANCE_PDF_URL,
            allow_redirects=True,
            stream=True
        )

        if attendance_pdf_resp.status_code == 200 :
            with open("Attendance.pdf", "wb") as f :
                for chunk in attendance_pdf_resp.iter_content(chunk_size=8192):
                    f.write(chunk)
            print("PDF downloaded successfully")
        else :
            print("Failed to download pdf : ", attendance_pdf_resp.status_code)

    def open_browser(self) :
        with sync_playwright() as p :
            browser = p.chromium.launch(headless=False)
            context = browser.new_context()

            context.add_cookies(self.cookies)

            page = context.new_page()

            page.goto(HOME_URL)

            input("Press Enter to close the browser....")
            browser.close()


    

def main():
    login = Login()

    login.load_session()
    login.do_login()

    print("Requesting OTP...")
    login.request_otp()
    print("OTP fetched:", login.otp)

    print("Verifying OTP...")
    login.verify_otp()
    print("OTP verification successful.")

    login.home()
    login.assignment()
    attendance = login.attendance()

    print("\n--- Attendance ---")
    for row in attendance:
        print(f"{row['subject']} ({row['code']}): {row['percentage']}")

    print("\n--- Select the subject for the assignment ---")
    for item in login.assignments:
        print(f"{item['sr_no']}. Subject: {item['subject']} | Assignment: {item['title']} | Status: {item['status']}")

    input_ass = int(input("Enter the Number: "))

    selected = next((item for item in login.assignments if item["sr_no"] == input_ass), None)
    if selected and selected["link"]:
        questions = login.subject_assignment(selected["link"])
        print("\n--- Questions ---")
        for q in questions:
            print("-", q)
    else:
        print("Invalid selection or no link found.")


if __name__ == "__main__" :
    main()