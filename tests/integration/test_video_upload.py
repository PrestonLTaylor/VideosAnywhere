from io import BytesIO
from flask.testing import FlaskClient
import pytest
from moto import mock_aws
from types_boto3_s3.client import S3Client

@pytest.fixture
def valid_video_chunk() -> tuple[BytesIO, str]:
    """
    Returns a valid `FileMultiDict` tuple that is expected to pass video uploading validation.
    """
    return (BytesIO(b"Test"), "valid.mp4")

@pytest.fixture(autouse=True)
def create_video_ingest_bucket(s3: S3Client, s3_region, video_ingest_bucket_name: str) -> None:
    """
    Automatically creates a video ingest bucket inside of the mocked s3 client.
    """
    s3.create_bucket(Bucket=video_ingest_bucket_name, CreateBucketConfiguration={"LocationConstraint": s3_region})

@pytest.fixture
def valid_upload_id(client: FlaskClient, valid_video_chunk: tuple[BytesIO, str]) -> str:
    """
    Returns a valid upload ID inside of the mocked s3 client using the start endpoint.
    """
    response = client.post("/video/upload/start", json={"filename": valid_video_chunk[1]})
    return response.get_json()["video_upload_id"]

@pytest.fixture
def valid_upload_id_with_uploads(client: FlaskClient, valid_video_chunk: tuple[BytesIO, str]) -> str:
    """
    Returns a valid upload ID inside of the mocked s3 client using the start endpoint that has an uploaded part.
    """
    response = client.post("/video/upload/start", json={"filename": valid_video_chunk[1]})

    valid_upload_id = response.get_json()["video_upload_id"]
    client.post("/video/upload/part", content_type="multipart/form-data",
                data={"video_upload_id": valid_upload_id, "dzchunkindex": 0, "video_chunk": valid_video_chunk})

    return valid_upload_id


def test_that_video_upload_page_is_accessable_as_html_using_get_request(client: FlaskClient):
    # Arrange

    # Act
    response = client.get("/video/upload")

    # Assert
    assert response.status_code == 200, "Response from the video upload page was not 200 OK."
    assert "text/html" in response.content_type, "Response from the video upload page was not a HTML file."

def test_that_video_upload_start_returns_unsupported_media_type_when_no_json_body_is_supplied(client: FlaskClient):
    # Arrange

    # Act
    response = client.post("/video/upload/start")

    # Assert
    assert response.status_code == 415, "Response from POST with no form was not 415 Unsupported Media Type."

def test_that_video_upload_start_returns_bad_request_when_no_filename_is_supplied(client: FlaskClient):
    # Arrange

    # Act
    response = client.post("/video/upload/start", json={})
    json = response.get_json()

    # Assert
    assert response.status_code == 400, "Response from POST with no filename was not 400 Bad Request."
    assert json is not None and "errors" in json, "Response from POST did not have correct validation errors."
    assert len(json["errors"]) == 1, "Response from POST did not have correct number of validation errors."
    assert "filename" in json["errors"], "Response from POST did not have an error that indicates a missing filename."

@mock_aws
def test_that_video_upload_start_returns_ok_with_an_aws_upload_id(s3: S3Client, video_ingest_bucket_name: str, client: FlaskClient):
    # Arrange
    json_body = {"filename": "valid.mp4"}

    # Act
    response = client.post("/video/upload/start", json=json_body)
    json = response.get_json()

    # Assert
    assert response.status_code == 200, "Response from POST was not 200 OK."
    assert json is not None and "video_upload_id" in json, "Response did not contain a video upload ID."

    uploads = s3.list_multipart_uploads(Bucket=video_ingest_bucket_name)["Uploads"]
    assert len(uploads) > 0 and "UploadId" in uploads[0], "Endpoint did not correctly start a multipart video upload."

    actual_video_upload_id = json["video_upload_id"]
    expected_video_upload_id = uploads[0]["UploadId"]
    assert actual_video_upload_id == expected_video_upload_id, "Response did not contain expected video upload ID from moto."

def test_that_video_upload_part_returns_bad_request_when_no_form_data_is_supplied(client: FlaskClient):
    # Arrange

    # Act
    response = client.post("/video/upload/part")
    json = response.get_json()

    # Assert
    assert response.status_code == 400, "Response from POST with no form was not 400 Bad Request."
    assert json is not None and "errors" in json, "Response from POST did not have correct validation errors."

def test_that_video_upload_part_returns_bad_request_when_no_video_upload_id_is_supplied(client: FlaskClient, valid_video_chunk: tuple[BytesIO, str]):
    # Arrange
    test_form_data = {"dzchunkindex": 0, "video_chunk": valid_video_chunk}

    # Act
    response = client.post("/video/upload/part", content_type="multipart/form-data", data=test_form_data)
    json = response.get_json()

    # Assert
    assert response.status_code == 400, "Response from POST with no video upload ID was not 400 Bad Request."
    assert json is not None and "errors" in json, "Response from POST did not have correct validation errors."
    assert len(json["errors"]) == 1, "Response from POST did not have correct number of validation errors."
    assert "video_upload_id" in json["errors"], "Response from POST did not have an error that indicates a missing video upload ID."

def test_that_video_upload_part_returns_bad_request_when_no_video_chunk_is_supplied(client: FlaskClient):
    # Arrange
    test_form_data = {"video_upload_id": "_", "dzchunkindex": 0}

    # Act
    response = client.post("/video/upload/part", content_type="multipart/form-data", data=test_form_data)
    json = response.get_json()

    # Assert
    assert response.status_code == 400, "Response from POST with no video chunk was not 400 Bad Request."
    assert json is not None and "errors" in json, "Response from POST did not have correct validation errors."
    assert len(json["errors"]) == 1, "Response from POST did not have correct number of validation errors."
    assert "video_chunk" in json["errors"], "Response from POST did not have an error that indicates a missing video chunk."

def test_that_video_upload_part_returns_bad_request_when_no_dzvideochunk_is_supplied(client: FlaskClient,  valid_video_chunk: tuple[BytesIO, str]):
    # Arrange
    test_form_data = {"video_upload_id": "_", "video_chunk": valid_video_chunk}

    # Act
    response = client.post("/video/upload/part", content_type="multipart/form-data", data=test_form_data)
    json = response.get_json()

    # Assert
    assert response.status_code == 400, "Response from POST with no video chunk was not 400 Bad Request."
    assert json is not None and "errors" in json, "Response from POST did not have correct validation errors."
    assert len(json["errors"]) == 1, "Response from POST did not have correct number of validation errors."
    assert "dzchunkindex" in json["errors"], "Response from POST did not have an error that indicates a missing video chunk."

def test_that_video_upload_part_returns_bad_request_when_invalid_file_chunk_is_supplied(client: FlaskClient):
    # Arrange
    test_form_data = {"video_upload_id": "_", "dzchunkindex": 0, "video_chunk": (BytesIO(b"Test"), "invalid.mp3")}

    # Act
    response = client.post("/video/upload/part", content_type="multipart/form-data", data=test_form_data)
    json = response.get_json()

    # Assert
    assert response.status_code == 400, "Response from POST with invalid file chunk was not 400 Bad Request."
    assert json is not None and "errors" in json, "Response from POST did not have correct validation errors."
    assert len(json["errors"]) == 1, "Response from POST did not have correct number of validation errors."
    assert "video_chunk" in json["errors"], "Response did not validate that a missing video upload id is an error."

@mock_aws
def test_that_video_upload_part_returns_bad_request_when_invalid_video_upload_id_is_supplied(client: FlaskClient, valid_video_chunk: tuple[BytesIO, str]):
    # Arrange
    json_body = { "video_upload_id": "invalid", "dzchunkindex": 0, "video_chunk": valid_video_chunk }

    # Act
    response = client.post("/video/upload/part", content_type="multipart/form-data", data=json_body)
    json = response.get_json()

    # Assert
    assert response.status_code == 400, "Response from POST with invalid video upload ID was not 400 Bad Request."
    assert json is not None and "errors" in json, "Response from POST did not have correct validation errors."
    assert len(json["errors"]) == 1, "Response from POST did not have correct number of validation errors."
    assert "video_upload_id" in json["errors"], "Response did not validate that a missing video upload id is an error."

@mock_aws
def test_that_video_upload_part_returns_no_content_when_valid_video_chunk_upload_form_is_supplied(s3: S3Client, client: FlaskClient,
        valid_video_chunk: tuple[BytesIO, str], valid_upload_id: str, video_ingest_bucket_name: str):
    # Arrange
    test_form_data = {"video_upload_id": valid_upload_id, "dzchunkindex": 0, "video_chunk": valid_video_chunk}

    # Act
    response = client.post("/video/upload/part", content_type="multipart/form-data", data=test_form_data)

    # Assert
    assert response.status_code == 204, "Response from POST with valid video chunk upload form was not 204 No Content."

    # NOTE: If we have a valid upload id we do not need the specific key (Might be a moto bug?)
    # If there are no parts in list_parts, the part we posted did not get uploaded correctly.
    parts = s3.list_parts(Bucket=video_ingest_bucket_name, UploadId=valid_upload_id, Key="key")
    assert "Parts" in parts, "Endpoint did not correctly upload part to s3."

def test_that_video_upload_end_returns_unsupported_media_type_when_no_json_body_is_supplied(client: FlaskClient):
    # Arrange

    # Act
    response = client.post("/video/upload/end")

    # Assert
    assert response.status_code == 415, "Response from POST with no form was not 415 Unsupported Media Type."

def test_that_video_upload_end_returns_bad_request_when_no_video_upload_id_is_supplied(client: FlaskClient):
    # Arrange

    # Act
    response = client.post("/video/upload/end", content_type="application/json", json={})
    json = response.get_json()

    # Assert
    assert response.status_code == 400, "Response from POST with no video upload ID was not 400 Bad Request."
    assert json is not None and "errors" in json, "Response from POST did not have correct validation errors."
    assert len(json["errors"]) == 1, "Response from POST did not have correct number of validation errors."
    assert "video_upload_id" in json["errors"], "Response did not validate that a missing video upload id is an error."

def test_that_video_upload_end_returns_bad_request_when_invalid_video_upload_id_is_supplied(client: FlaskClient):
    # Arrange
    json_body = { "video_upload_id": "invalid" }

    # Act
    response = client.post("/video/upload/end", content_type="application/json", json=json_body)
    json = response.get_json()

    # Assert
    assert response.status_code == 400, "Response from POST with invalid upload ID was not 400 Bad Request."
    assert json is not None and "errors" in json, "Response from POST did not have correct validation errors."
    assert len(json["errors"]) == 1, "Response from POST did not have correct number of validation errors."
    assert "video_upload_id" in json["errors"], "Response did not validate that a missing video upload id is an error."

def test_that_video_upload_end_returns_bad_request_when_no_parts_are_uploaded(client: FlaskClient, valid_upload_id: str):
    # Arrange
    json_body = { "video_upload_id": valid_upload_id }

    # Act
    response = client.post("/video/upload/end", content_type="application/json", json=json_body)
    json = response.get_json()


    # Assert
    assert response.status_code == 400, "Response from POST with invalid upload ID was not 400 Bad Request."
    assert json is not None and "errors" in json, "Response from POST did not have correct validation errors."
    assert len(json["errors"]) == 1, "Response from POST did not have correct number of validation errors."
    assert "video_upload_id" in json["errors"], "Response did not validate that a missing video upload id is an error."

@mock_aws
def test_that_video_upload_end_returns_created_when_valid_video_upload_is_supplied(s3: S3Client, client: FlaskClient, valid_upload_id_with_uploads: str,
        video_ingest_bucket_name: str):
    # Arrange
    json_body = { "video_upload_id": valid_upload_id_with_uploads }

    # Act
    response = client.post("/video/upload/end", content_type="application/json", json=json_body)
    location_header = response.headers.get("Location")

    # Assert
    assert response.status_code == 201, "Response from POST with valid video upload ID was not 201 Created."
    assert location_header is not None and "amazonaws" in location_header, "Response from POST did not have expected location header."

    objects = s3.list_objects_v2(Bucket=video_ingest_bucket_name)
    assert "Contents" in objects, "Endpoint did not correctly end a multipart video upload."


@mock_aws
def test_that_a_full_simulated_upload_is_successful(client: FlaskClient, valid_video_chunk: tuple[BytesIO, str]):
    # Arrange

    # Act
    response_start = client.post("/video/upload/start", json={"filename": valid_video_chunk[1]})
    video_id = response_start.get_json()["video_upload_id"]

    response_chunk = client.post("/video/upload/part", content_type="multipart/form-data", data={"video_upload_id": video_id, "dzchunkindex": 0, "video_chunk": valid_video_chunk})
    response_end = client.post("/video/upload/end", content_type="application/json", json={ "video_upload_id": video_id })

    # Assert
    assert response_start.status_code == 200, "Response from start POST was not 200 OK."
    assert response_chunk.status_code == 204, "Response from part POST was not 204 No Content."
    assert response_end.status_code == 201, "Response from end POST was not 201 Created."
