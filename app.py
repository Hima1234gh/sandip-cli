import os
import re
import requests
from captcha import SolveCaptcha
from getotp import OTPReader

BASE_URL = "https://sferp.sandipuniversity.com"
LOGIN_URL = f"{BASE_URL}/login"
OTP_PAGE_URL = f"{BASE_URL}/login/otp_login"
OTP_SUBMIT_URL = f"{BASE_URL}/login/otp_login_submit"
OTP_VERIFY_URL = f"{BASE_URL}/login/otp_login_verify"
HOME_URL = f"{BASE_URL}/home"

SIGNIN_USERNAME = os.environ("SIGNIN_USERNAME")
SIGNIN_PASSWORD = os.environ("ERP_PASSWORD")
EMAIL = os.environ("EMAIL_ID")

solver = SolveCaptcha(LOGIN_URL)
token = solver.solve_captcha()

session = requests.Session()

session.headers.update({
    "User-Agent" : solver.transfer_session()
})

for cookie in solver.transfer_cookies() :
    session.cookies.set(
        name=cookie["name"],
        value=cookie["value"],
        domain=cookie["domain"],
        path=cookie["path"]
    )



# Step 1: GET /login (ensures initial cookies/CSRF if not already populated)
login_page_resp = session.get(LOGIN_URL, allow_redirects=True)
login_page_resp.raise_for_status()

csrf_token = solver.csrf_token 

# Step 2: POST /login
login_resp = session.post(
    LOGIN_URL,
    data={
        "uttype": "student",
        "signin_username": SIGNIN_USERNAME,
        "signin_password": SIGNIN_PASSWORD,
        "g-recaptcha-response": token,
        "ci_csrf_token": csrf_token,
        "submit": "Signing In...",
    },
    allow_redirects=False,
)


print("LOGIN:", login_resp.status_code, login_resp.headers.get("Location"))
if login_resp.status_code in (301, 302, 303):
    session.get(
        requests.compat.urljoin(BASE_URL, login_resp.headers["Location"]),
        allow_redirects=True,
    )

with OTPReader() as reader :
    reader.mark()
    submit_otp_resp = session.post(
        "https://sferp.sandipuniversity.com/login/otp_login_submit",
        data= {
            "signin_username" : "112024003",
            "roles_id" : "4",
            "login_method" : "email",
            "otp" : "Sending OTP..." 
        }
    )

    otp = reader.wait_for_otp()

    if otp :
        print("OTP found : ", otp)
        print("Logining with otp : ", otp)
    verify_otp_resp = session.post(
        OTP_VERIFY_URL,
        data={       	
            "otp"	: otp,
            "mobile_no"	: EMAIL,
            "username"	: "112024003",
            "roles_id" : "4",
            "ci_csrf_token" : "",
            "votp" : "Verifying...",
        },
        allow_redirects= False
    )

    if verify_otp_resp.status_code == 303 :
        print("Login successful")
        print("Redirecting to : ", verify_otp_resp.url)


home_page = session.get(
    HOME_URL,
    allow_redirects=False
)

