from Services.multipart_upload_part_number_validation import MultipartUploadPartNumberRequired
from wtforms.validators import StopValidation
import pytest

@pytest.fixture
def validator() -> MultipartUploadPartNumberRequired:
    """
    Returns a `MultipartUploadPartNumberRequired` instance for testing.
    """
    # NOTE: Message = "" stops gettext being called on field.
    return MultipartUploadPartNumberRequired(message="")

class TestField:
    data: str | None
    errors: list

invalid_part_numbers = [ None, "-1", "10000", "10002", "100000", "500000", "abc", "--0", "1.2" ]

@pytest.mark.parametrize("part_number", invalid_part_numbers)
def test_that_an_invalid_part_number_does_not_pass_validation(validator: MultipartUploadPartNumberRequired, part_number: str | None):
    # Arrange
    field = TestField()
    field.data = part_number
    field.errors = []

    # Act
    with pytest.raises(StopValidation):
        validator(None, field)

    # Assert

valid_part_numbers = [ "0", "1", "500", "9999" ]

@pytest.mark.parametrize("part_number", valid_part_numbers)
def test_that_a_valid_part_number_is_passes_validation(validator: MultipartUploadPartNumberRequired, part_number: str):
    # Arrange
    field = TestField()
    field.data = part_number
    field.errors = []

    # Act
    validator(None, field)

    # Assert