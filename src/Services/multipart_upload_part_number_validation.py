from wtforms.validators import StopValidation

class MultipartUploadPartNumberRequired:
    """
    Validates that input is a valid multipart upload part number.

    As required by the S3 API a part number is 1 to 10,000 (inclusive):
    https://docs.aws.amazon.com/AmazonS3/latest/userguide/qfacts.html
    """

    def __init__(self, message=None):
        self.message = message
        self.field_flags = {"required": True}

    # TODO: Should do logging if a dzchunkindex is invalid (probably a bug or malicious payload.)
    def __call__(self, form, field):
        if self.__is_valid_multipart_upload_part_number(field.data):
            return

        if self.message is None:
            message = field.gettext("This field is required to be a valid S3 multipart upload part number.")
        else:
            message = self.message

        field.errors[:] = []
        raise StopValidation(message)

    def __is_valid_multipart_upload_part_number(self, data):
        if data is None:
            return False

        if not data.isdecimal():
            return False

        as_part_number = int(data) + 1
        if as_part_number < 1 or as_part_number > 10000:
            return False

        return True
