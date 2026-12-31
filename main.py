import os
import requests
from captcha import SolveCaptcha
from getotp import OTPReader

BASE_URL = "https://sferp.sandipuniversity.com"
LOGIN_URL = f"{BASE_URL}/login"
OTP_PAGE_URL = f"{BASE_URL}/login/otp_login"
OTP_SUBMIT_URL = f"{BASE_URL}/login/otp_login_submit"
OTP_VERIFY_URL = f"{BASE_URL}/login/otp_login_verify"
HOME_URL = f"{BASE_URL}/home"
ASSIGNMENT_URL = f"{BASE_URL}/Student_assignments"

SIGNIN_USERNAME = os.getenv("SIGNIN_USERNAME")
SIGNIN_PASSWORD = os.getenv("ERP_PASSWORD")
EMAIL = os.getenv("EMAIL_ID")

class Login():
    def __init__(self):
        self.session = None
        self.cookies = None
        self.token : str = None
        self.solver = None
        self.otp : str = None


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

    def request_otp(self):
        """Requests the OTP.
        Returns the Request page status code"""

        with OTPReader() as reader :
            reader.mark()
            submit_otp_resp = self.session.post(
                OTP_SUBMIT_URL,
                data= {
                    "signin_username" : "112024003",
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

    def verify_otp(self) :
        """Verify the OTP.
        Returns the Verify otp status code"""
        verify_otp_resp = self.session.post(
            OTP_VERIFY_URL,
            data={       	
                "otp"	: self.otp,
                "mobile_no"	: EMAIL,
                "username"	: "112024003",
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

        return home_page.text

def main() :
    login = Login()

    while True :
        login.load_session()

        login_page = login.do_login()


        print("Requesting for the OTP...")

        request_otp = login.request_otp()

        
        print("Requested for OTP...")

        print("OTP fetched : ", login.otp)
        print("Verifying OTP...")

        verify_otp = login.verify_otp()

        
        print("OTP verfication successful..")

        break
       



if __name__ == "__main__" :
    main()
    