from dotenv import load_dotenv
import os
from tzlocal import get_localzone_name

load_dotenv()

USER = os.getenv("SIGICOM_USER")
TOKEN = os.getenv("SIGICOM_TOKEN")
SIGICOM_IP = os.getenv("SIGICOM_IP")
HEADER = {"Accept": "application/json", "Content-Type": "application/json"}
SERVER_TZ = get_localzone_name()