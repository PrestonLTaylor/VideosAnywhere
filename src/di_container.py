from dependency_injector import containers, providers
from Services.s3_video_uploader_service import S3VideoUploaderService

class DIContainer(containers.DeclarativeContainer):
    # TODO: Programatically collect views to wire
    wiring_config = containers.WiringConfiguration(modules=["VideoUpload.video_upload_view"])

    config = providers.Configuration()

    video_uploader_service: providers.Factory[S3VideoUploaderService] = providers.Factory(S3VideoUploaderService, s3_bucket_name=config.VIDEO_INGEST_BUCKET)