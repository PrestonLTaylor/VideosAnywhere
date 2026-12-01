import pytest
import uuid
from io import BytesIO
from pytest_mock import MockFixture
from werkzeug.datastructures import FileStorage
from Services.s3_video_uploader_service import S3VideoUploaderService

EXPECTED_BUCKET_NAME: str = "bucket"

@pytest.fixture
def s3_mock(mocker: MockFixture):
    """
    Return a mock to represent an S3 client.
    """
    return mocker.Mock()

@pytest.fixture
def s3_client_factory_mock(mocker: MockFixture, s3_mock):
    """
    Return a mocked `S3ClientFactory` to use the s3 client mock.
    """
    s3_client_factory_mock = mocker.Mock()
    s3_client_factory_mock.create.return_value = s3_mock
    return s3_client_factory_mock

@pytest.fixture
def sut(s3_client_factory_mock) -> S3VideoUploaderService:
    """
    Returns an instance of the `S3VideoUploaderService` with the mocked s3 client factory.
    """
    return S3VideoUploaderService(EXPECTED_BUCKET_NAME, s3_client_factory_mock)

def test_that_start_multi_part_video_upload_raises_value_error_with_empty_filename(sut: S3VideoUploaderService):
    # Arrange

    # Act
    # Assert
    with pytest.raises(ValueError):
        sut.start_multipart_video_upload("")

def test_that_start_multi_part_video_upload_returns_expected_video_upload_id(sut: S3VideoUploaderService, s3_mock):
    # Arrange
    filename = "video.mp4"
    # NOTE: We use uuid to make sure upload_ids are seperate between tests.
    expected_upload_id = str(uuid.uuid4())
    expected_response = { "UploadId": expected_upload_id }

    s3_mock.create_multipart_upload.return_value = expected_response

    # Act
    actual_upload_id = sut.start_multipart_video_upload(filename)

    # Assert
    assert expected_upload_id == actual_upload_id, "Expected upload id was not returned."
    assert s3_mock.create_multipart_upload.call_count == 1

    kwargs = s3_mock.create_multipart_upload.call_args.kwargs
    assert kwargs["Bucket"] == EXPECTED_BUCKET_NAME, "Expected bucket name was not used in call."
    assert filename in kwargs["Key"], "Expected key was not used in call."

def test_that_is_valid_upload_id_returns_false_for_invalid_upload_id(sut: S3VideoUploaderService, s3_mock):
    # Arrange
    valid_upload_id = str(uuid.uuid4())
    s3_mock.create_multipart_upload.return_value =  { "UploadId": valid_upload_id }
    sut.start_multipart_video_upload("video.mp4")

    # Act
    is_valid = sut.is_valid_upload_id(valid_upload_id + "INVALID")

    # Assert
    assert not is_valid, "Expected upload id to be invalid."

def test_that_is_valid_upload_id_returns_true_for_valid_upload_id(sut: S3VideoUploaderService, s3_mock):
    # Arrange
    valid_upload_id = str(uuid.uuid4())
    s3_mock.create_multipart_upload.return_value =  { "UploadId": valid_upload_id }
    sut.start_multipart_video_upload("video.mp4")

    # Act
    is_valid = sut.is_valid_upload_id(valid_upload_id)

    # Assert
    assert is_valid, "Expected upload id to be valid."

def test_that_upload_video_part_raises_value_error_when_given_invalid_upload_id(sut: S3VideoUploaderService):
    # Arrange

    # Act
    # Assert
    with pytest.raises(ValueError):
        sut.upload_video_part(FileStorage(), "", 1)

invalid_part_numbers = [ -1, 0, 10001, 10002, 500000 ]

@pytest.mark.parametrize("invalid_part_number", invalid_part_numbers)
def test_that_upload_video_part_raises_value_error_when_given_invalid_part_number(sut: S3VideoUploaderService, s3_mock, invalid_part_number: int):
    # Arrange
    filename = "video.mp4"
    valid_upload_id = str(uuid.uuid4())
    s3_mock.create_multipart_upload.return_value =  { "UploadId": valid_upload_id }
    sut.start_multipart_video_upload(filename)

    # Act
    # Assert
    with pytest.raises(ValueError):
        sut.upload_video_part(FileStorage(), valid_upload_id, invalid_part_number)

def test_that_upload_video_part_with_valid_arguments_uploads_part_to_s3(sut: S3VideoUploaderService, s3_mock):
    # Arrange
    filename = "video.mp4"
    expected_part_number = 1
    valid_upload_id = str(uuid.uuid4())
    expected_body = BytesIO(b"data")

    s3_mock.create_multipart_upload.return_value =  { "UploadId": valid_upload_id }
    sut.start_multipart_video_upload(filename)

    s3_mock.upload_part.return_value = { "ETag": "ETag" }

    # Act
    sut.upload_video_part(FileStorage(stream=expected_body), valid_upload_id, expected_part_number)

    # Assert
    assert s3_mock.upload_part.call_count == 1

    kwargs = s3_mock.upload_part.call_args.kwargs
    assert kwargs["Bucket"] == EXPECTED_BUCKET_NAME, "Expected bucket name was not used in call."
    assert filename in kwargs["Key"], "Expected key was not used in call."
    assert kwargs["UploadId"] == valid_upload_id, "Expected upload ID was not used in call."
    assert kwargs["PartNumber"] == expected_part_number, "Expected part number was not used in call."
    assert kwargs["Body"] == expected_body, "Expected body was not used in call."

def test_that_end_upload_video_raises_value_error_when_given_invalid_upload_id(sut: S3VideoUploaderService):
    # Arrange

    # Act
    # Assert
    with pytest.raises(ValueError):
        sut.end_multipart_video_upload("")

def test_that_end_upload_video_raises_value_error_when_no_parts_are_uploaded(sut: S3VideoUploaderService, s3_mock):
    # Arrange
    filename = "video.mp4"
    valid_upload_id = str(uuid.uuid4())
    s3_mock.create_multipart_upload.return_value =  { "UploadId": valid_upload_id }
    sut.start_multipart_video_upload(filename)

    # Act
    # Assert
    with pytest.raises(ValueError):
        sut.end_multipart_video_upload(valid_upload_id)

def test_that_end_upload_video_with_valid_arguments_returns_video_location(sut: S3VideoUploaderService, s3_mock):
    # Arrange
    filename = "video.mp4"
    valid_upload_id = str(uuid.uuid4())
    expected_location = "location"
    expected_part_number = 1
    expected_etag = "ExpectedETag"

    s3_mock.create_multipart_upload.return_value =  { "UploadId": valid_upload_id }
    sut.start_multipart_video_upload(filename)
    s3_mock.upload_part.return_value = { "ETag": expected_etag }
    s3_mock.complete_multipart_upload.return_value = { "Location": expected_location }

    sut.upload_video_part(FileStorage(stream=BytesIO()), valid_upload_id, expected_part_number)

    # Act
    actual_location = sut.end_multipart_video_upload(valid_upload_id)

    # Assert
    assert actual_location == expected_location, "Expected location was not returned."

    assert s3_mock.complete_multipart_upload.call_count == 1

    kwargs = s3_mock.complete_multipart_upload.call_args.kwargs
    assert kwargs["Bucket"] == EXPECTED_BUCKET_NAME, "Expected bucket name was not used in call."
    assert filename in kwargs["Key"], "Expected key was not used in call."
    assert kwargs["UploadId"] == valid_upload_id, "Expected upload ID was not used in call."

    actual_part = kwargs["MultipartUpload"]["Parts"][0]
    assert actual_part["PartNumber"] == expected_part_number, "Expected part number was not used in call."
    assert actual_part["ETag"] == expected_etag, "Expected ETag was not used in call."
