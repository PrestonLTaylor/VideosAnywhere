import boto3
from types_boto3_s3.client import S3Client

class S3ClientFactory:
    """
    A simple factory for creating `S3Client`. Useful for testing and multi-threading safety (1 S3Client per thread).
    """

    def create(self) -> S3Client:
        """
        Returns a new instance of a `S3Client`.
        """
        return boto3.client("s3", region_name="eu-north-1")