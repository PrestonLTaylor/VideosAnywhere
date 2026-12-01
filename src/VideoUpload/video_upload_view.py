from flask import Flask, render_template, make_response, jsonify, request
from VideoUpload.video_chunk_upload_form import VideoChunkUploadForm
from werkzeug.utils import secure_filename
from dependency_injector.wiring import inject, Provide
from Services.s3_video_uploader_service import S3VideoUploaderService
from di_container import DIContainer

# TODO: Ensure modular monolith structure being used.
def add_video_upload_routes(app: Flask) -> None:
    """
    Adds the route "/video/upload" to use the `video_upload_get` function on GET requests.
    Adds the route "/video/upload/start" to use the `video_upload_start` function on POST requests.
    Adds the route "/video/upload/part" to use the `video_upload_part` function on POST requests.
    Adds the route "/video/upload/end" to use the `video_upload_end` function on POST requests.
    """
    app.add_url_rule("/video/upload", view_func=video_upload_get, methods=["GET"])
    app.add_url_rule("/video/upload/start", view_func=video_upload_start, methods=["POST"])
    app.add_url_rule("/video/upload/part", view_func=video_upload_part, methods=["POST"])
    app.add_url_rule("/video/upload/end", view_func=video_upload_end, methods=["POST"])

def video_upload_get() -> str:
    form = VideoChunkUploadForm()

    return render_template("video_upload.html", form=form)

# TODO: Improve google-style docstring for these endpoints.
@inject
def video_upload_start(s3_video_uploader_serivce: S3VideoUploaderService = Provide[DIContainer.video_uploader_service]):
    """
    Initiates a multi-part upload with a client and returns an upload ID for the client to use when uploading chunks.

    Returns:
        Bad Request: If no filename is supplied in the json body.

        OK: If starting a multipart upload is successful, returns the upload ID for the client.
    """
    filename = request.json.get("filename")

    if not filename:
        return make_response(jsonify({"errors": {"filename": ["This field is required."]}}), 400)

    upload_id = s3_video_uploader_serivce.start_multipart_video_upload(secure_filename(filename))
    return make_response(jsonify({"video_upload_id": upload_id}), 200)

@inject
def video_upload_part(s3_video_uploader_serivce: S3VideoUploaderService = Provide[DIContainer.video_uploader_service]):
    """
    Recieves a chunk of a video from a client and its respective upload ID.

    Returns:
        Bad Request: If supplied form fails validation.

        No Content: If video part was successfully uploaded.
    """
    form = VideoChunkUploadForm()

    if not form.validate():
        return make_response(jsonify({"errors": form.errors}), 400)

    assert form.video_upload_id.data is not None
    if not s3_video_uploader_serivce.is_valid_upload_id(form.video_upload_id.data):
        return make_response(jsonify({"errors": {"video_upload_id": "An invalid video upload ID was supplied."}}), 400)

    assert form.dzchunkindex.data is not None
    s3_video_uploader_serivce.upload_video_part(form.video_chunk.data, form.video_upload_id.data, int(form.dzchunkindex.data) + 1)

    return ("", 204)

@inject
def video_upload_end(s3_video_uploader_serivce: S3VideoUploaderService = Provide[DIContainer.video_uploader_service]):
    """
    Ends a multi-part upload with a client, signifying that the client has uploaded the whole video.
    The endpoint returns the location of where to access the uploaded video from the Location header.

    Returns:
        Bad Request: If supplied video upload ID is invalid or no parts were uploaded.

        Created: If successfully ended the multipart upload to s3.
    """
    video_upload_id = request.json.get("video_upload_id")

    if not video_upload_id:
        return make_response(jsonify({"errors": {"video_upload_id": ["This field is required."]}}), 400)

    if not s3_video_uploader_serivce.is_valid_upload_id(video_upload_id):
        return make_response(jsonify({"errors": {"video_upload_id": "An invalid video upload ID was supplied."}}), 400)

    if not s3_video_uploader_serivce.has_uploaded_parts(video_upload_id):
        return make_response(jsonify({"errors": {"video_upload_id": "Did not upload any parts for the supplied video upload ID."}}), 400)

    video_location = s3_video_uploader_serivce.end_multipart_video_upload(video_upload_id)

    created_response = make_response(jsonify({}), 201)
    created_response.headers["Location"] = video_location

    return created_response