from werkzeug.datastructures import FileStorage
from Services.s3_client_factory import S3ClientFactory
from types_boto3_s3.client import S3Client
from types_boto3_s3.type_defs import CompletedPartTypeDef
import uuid

class S3VideoUploaderService:
    """
    An injectable service for uploading videos to an S3 bucket.

    Attributes:
        s3_bucket_name: Name of the bucket to use within s3 for raw video upload.
    """

    # TODO: Maybe move to single injectable service or find better solution?
    # TODO: If we keep this maybe include a timeout to remove entities and abort hanging uploads.
    __UPLOAD_ID_TO_S3_KEY: dict[str, str] = dict()
    __UPLOAD_ID_TO_COMPLETED_PARTS: dict[str, list[CompletedPartTypeDef]] = dict()

    def __init__(self, s3_bucket_name: str, s3_client_factory: S3ClientFactory = S3ClientFactory()) -> None:
        self.__s3_bucket_name = s3_bucket_name
        self.__s3_client = s3_client_factory.create()

    def start_multipart_video_upload(self, filename: str) -> str:
        """
        Initiates a multi-part upload with the s3 bucket where videos will be uploaded.

        Returns:
            UploadId: The upload ID to associate the parts of the multipart upload.
        """
        if len(filename) <= 0:
            raise ValueError("Filename is required to not be empty.")

        # TODO: Timeout from environement variable/config.
        # NOTE: We use a uuid to prevent clashes with same filenames.
        bucket_key = f"{uuid.uuid4()}-{filename}"
        response = self.__s3_client.create_multipart_upload(Bucket=self.__s3_bucket_name, Key=bucket_key)

        # TODO: Error handling
        upload_id = response["UploadId"]

        self.__UPLOAD_ID_TO_S3_KEY.update({upload_id: bucket_key})

        return upload_id

    def is_valid_upload_id(self, upload_id: str) -> bool:
        return upload_id in self.__UPLOAD_ID_TO_S3_KEY

    def upload_video_part(self, file_chunk: FileStorage, upload_id: str, chunk_index: int) -> None:
        """
        Initiates a multi-part upload with the s3 bucket where videos will be uploaded.

        Raises:
            ValueError: If `upload_id` is not a valid multipart upload for s3.

        Returns:
            UploadId: The upload ID to associate the parts of the multipart upload.
        """
        if chunk_index < 1 or chunk_index > 10000:
            raise ValueError("Invalid chunk index as argument")

        if not self.is_valid_upload_id(upload_id):
            raise ValueError("Invalid video upload ID as argument")

        bucket_key = self.__UPLOAD_ID_TO_S3_KEY[upload_id]
        response = self.__s3_client.upload_part(Bucket=self.__s3_bucket_name, Key=bucket_key, UploadId=upload_id, PartNumber=chunk_index, Body=file_chunk.stream)

        if not upload_id in self.__UPLOAD_ID_TO_COMPLETED_PARTS:
            self.__UPLOAD_ID_TO_COMPLETED_PARTS.update({upload_id: []})

        self.__UPLOAD_ID_TO_COMPLETED_PARTS[upload_id].append(CompletedPartTypeDef(ETag=response["ETag"], PartNumber=chunk_index))

    def has_uploaded_parts(self, upload_id: str) -> bool:
        return upload_id in self.__UPLOAD_ID_TO_COMPLETED_PARTS

    def end_multipart_video_upload(self, upload_id: str) -> str:
        """
        Ends a multi-part upload with the upload ID and signals to s3 to add the file as a file in the video ingest bucket.

        Raises:
            ValueError: If `upload_id` is not a valid multipart upload for s3.

        Returns:
            Location that the user can access their video.
        """
        # TODO: Custom VideoUploadError, that is automatically converted into a correct json response.
        if not self.is_valid_upload_id(upload_id):
            raise ValueError("Invalid upload ID as argument")

        if not self.has_uploaded_parts(upload_id):
            raise ValueError("Tried to end multipart video upload without uploading any parts.")

        # TODO: Note that if CompleteMultipartUpload fails, applications should be prepared to retry any failed requests (including 500 error responses). 
        # For more information, see Amazon S3 Error Best Practices.
        bucket_key = self.__UPLOAD_ID_TO_S3_KEY[upload_id]
        completed_parts = self.__UPLOAD_ID_TO_COMPLETED_PARTS[upload_id]
        response = self.__s3_client.complete_multipart_upload(Bucket=self.__s3_bucket_name, Key=bucket_key, UploadId=upload_id, MultipartUpload={"Parts": completed_parts})
        return response["Location"]


    __s3_bucket_name: str
    __s3_client: S3Client
