"""SMS Notification Module."""

import logging
import time
from typing import Optional
from twilio.rest import Client
from config import TWILIO_ACCOUNT_SID, TWILIO_AUTH_TOKEN, TWILIO_PHONE_NUMBER, USER_PHONE_NUMBER, SMS_COOLDOWN, IS_SMS_CONFIGURED

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


class SMSNotifier:
    def __init__(self):
        self._client: Optional[Client] = None
        self._last_sms_time: float = 0
        if IS_SMS_CONFIGURED:
            try:
                self._client = Client(TWILIO_ACCOUNT_SID, TWILIO_AUTH_TOKEN)
                logger.info("SMS Notifier ready")
            except Exception as e:
                logger.error("SMS init failed: %s", e)
        else:
            logger.warning("SMS not configured")

    def can_send_sms(self) -> bool:
        return (time.time() - self._last_sms_time) >= SMS_COOLDOWN

    def send_unknown_face_alert(self, face_count: int = 1) -> bool:
        if not self._client or not self.can_send_sms():
            return False
        try:
            msg = f"SECURITY ALERT!\n\nUnknown face detected!\nTime: {time.strftime('%Y-%m-%d %H:%M:%S')}\nFaces: {face_count}"
            result = self._client.messages.create(body=msg, from_=TWILIO_PHONE_NUMBER, to=USER_PHONE_NUMBER)
            self._last_sms_time = time.time()
            logger.info("SMS sent: %s", result.sid)
            return True
        except Exception as e:
            logger.error("SMS failed: %s", e)
            return False

    def send_test_sms(self) -> bool:
        if not self._client:
            return False
        try:
            result = self._client.messages.create(body="CCTV Test - SMS working!", from_=TWILIO_PHONE_NUMBER, to=USER_PHONE_NUMBER)
            logger.info("Test SMS sent: %s", result.sid)
            return True
        except Exception as e:
            logger.error("Test SMS failed: %s", e)
            return False
