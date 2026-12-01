import os
import warnings

class Config:
    """
    A storage class for storing all the configuration for the flask application.

    Attributes:
        FRONTEND_PORT: A port number that the flask application will listen for requests from.
        SECRET_KEY: A secret key used to set flask's secret key.
        VIDEO_INGEST_BUCKET: The name of an s3 bucket where raw videos will be uploaded. (Default = "video-ingest")
    """
    def __init__(self):
        frontend_port_env = os.getenv("FRONTEND_PORT") or ""
        self.FRONTEND_PORT = int(frontend_port_env) if frontend_port_env.isdecimal() else 5000

        secret_key = os.getenv("SECRET_KEY")
        if not secret_key:
            warnings.warn("SECRET_KEY was not set, defaulting to a random value. This will break anything that relies on " \
            "flask's secret key being consistent", RuntimeWarning)
            import random
            import string
            secret_key = ''.join(random.choices(string.printable, k=32))

        self.SECRET_KEY = secret_key

        self.VIDEO_INGEST_BUCKET = os.getenv("VIDEO_INGEST_BUCKET") or "video-ingest"

    FRONTEND_PORT: int

    SECRET_KEY: str

    VIDEO_INGEST_BUCKET: str