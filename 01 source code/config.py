from dotenv import load_dotenv
import os

load_dotenv()

USER = os.getenv("SIGICOM_USER")
TOKEN = os.getenv("SIGICOM_TOKEN")
HEADER = {"Accept": "application/json", "Content-Type": "application/json"}