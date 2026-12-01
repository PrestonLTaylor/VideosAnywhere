import pytest
from app import app
from flask.testing import FlaskClient, FlaskCliRunner
import os
from typing import Literal, Generator
from moto import mock_aws
import boto3
from unittest.mock import patch
from types_boto3_s3.client import S3Client

@pytest.fixture()
def s3_region() -> Literal["eu-north-1"]:
    """
    Returns the s3 region that will be used within moto.
    """
    return "eu-north-1"

@pytest.fixture()
def video_ingest_bucket_name() -> str:
    """
    Returns the s3 bucket name that will be used within moto for video ingest.
    Uses the VIDEO_INGEST_BUCKET environment variables or the default of "video-ingest".
    This is consistent with what the application would use for the bucket name.
    """
    return os.getenv("VIDEO_INGEST_BUCKET") or "video-ingest"

@pytest.fixture(autouse=True)
def setup_aws_environment_variables(s3_region):
    """
    Setups consistent (but not production) environment variables for AWS.
    """
    os.environ["AWS_ACCESS_KEY_ID"] = "testing"
    os.environ["AWS_SECRET_ACCESS_KEY"] = "testing"
    os.environ["AWS_SECURITY_TOKEN"] = "testing"
    os.environ["AWS_SESSION_TOKEN"] = "testing"
    os.environ["AWS_DEFAULT_REGION"] = s3_region

@pytest.fixture
def s3(s3_region) -> Generator[S3Client, None, None]:
    """
    Return a mocked S3 client and patches the `S3ClientFactory` to use the mocked s3 client
    """
    with mock_aws():
        s3 = boto3.client("s3", region_name=s3_region)
        with patch("Services.s3_client_factory.S3ClientFactory.create", new=lambda _: s3):
            yield s3

@pytest.fixture()
def client() -> FlaskClient:
    """
    Returns a `FlaskClient` instance for the flask app during the test session with CSRF disabled.
    """
    client = app.test_client()
    client.application.config["WTF_CSRF_ENABLED"] = False
    return client

@pytest.fixture()
def runner() -> FlaskCliRunner:
    """
    Returns a `FlaskCliRunner` instance for the flask app during the test session.
    """
    return app.test_cli_runner()
