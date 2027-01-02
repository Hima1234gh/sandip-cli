"""Fetch the OTP from the given email address"""

import email
import imaplib
import os
import re
import time
from email import policy


class OTPReader:
    """Reads the current login OTP from an email inbox over IMAP."""

    def __init__(self,
                 sender="sandipuniversity.edu.in", host="imap.gmail.com"):
        self.email_id = os.environ["EMAIL_ID"]
        self.app_password = os.environ["EMAIL_APP_PASSWORD"]
        self.sender = sender
        self.host = host
        self.imap = None
        self.last_uid = 0

    def __enter__(self):
        """Login into the email using app password."""
        self.imap = imaplib.IMAP4_SSL(self.host)
        self.imap.login(self.email_id, self.app_password)
        self.imap.select("INBOX")
        return self

    def __exit__(self, *exc):
        """Logout the email."""
        self.imap.logout()

    def mark(self):
        """Loads all fresh emails from the email account"""
        """Call BEFORE requesting the OTP, so old mails are ignored."""
        self.imap.noop()
        _, data = self.imap.uid("search", None, "ALL")
        uids = data[0].split()
        self.last_uid = int(uids[-1]) if uids else 0

    def wait_for_otp(self, timeout=60, interval=3):
        """Waits for the OTP and reads the newest OTP on the email page from the corresponding sender."""
        end = time.time() + timeout
        query = f'(UID {self.last_uid + 1}:* FROM "{self.sender}")'

        while time.time() < end:
            self.imap.noop()  # refresh the mailbox
            _, data = self.imap.uid("search", None, query)

            # newest first; "n:*" can return an old mail, so check the UID
            for uid in reversed(data[0].split()):
                if int(uid) <= self.last_uid:
                    continue
                _, msg_data = self.imap.uid("fetch", uid, "(BODY.PEEK[])")
                otp = self._extract_otp(msg_data[0][1])
                if otp:
                    return otp

            time.sleep(interval)

        raise TimeoutError("No OTP email arrived in time")

    @staticmethod
    def _extract_otp(raw_bytes):
        msg = email.message_from_bytes(raw_bytes, policy=policy.default)
        # HTML first: the ERP mail's plain-text part is only a placeholder
        part = msg.get_body(preferencelist=("html", "plain"))
        if part is None:
            return None

        text = re.sub(r"<[^>]+>", " ", part.get_content())
        text = " ".join(text.split())

        match = re.search(r"OTP is\s*:\s*(\d{4,8})", text, re.IGNORECASE)
        return match.group(1) if match else None


if __name__ == "__main__":
    with OTPReader(os.environ["EMAIL_ID"],
                   os.environ["EMAIL_APP_PASSWORD"]) as reader:
        reader.mark()
        input("Request the OTP now, then press Enter...")
        print("OTP:", reader.wait_for_otp())