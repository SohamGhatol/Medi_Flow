import io
import os
import pytest
from werkzeug.datastructures import FileStorage
from utils.files import save_upload
from errors import ValidationError


def test_upload_validation_security(tmp_path):
    dest_dir = str(tmp_path / "uploads")

    # 1. Disallowed extension (.php)
    php_storage = FileStorage(stream=io.BytesIO(b"<?php echo 'bad'; ?>"), filename="shell.php")
    with pytest.raises(ValidationError) as exc:
        save_upload(php_storage, dest_dir)
    assert "Unsupported file type" in str(exc.value)

    # 2. Content mismatch (.jpg extension but text/script content)
    fake_jpg = FileStorage(stream=io.BytesIO(b"<?php echo 'bad'; ?>"), filename="photo.jpg")
    with pytest.raises(ValidationError) as exc:
        save_upload(fake_jpg, dest_dir)
    assert "File content does not match" in str(exc.value)

    # 3. Path traversal filename is neutralized into random UUID
    traversal_png = FileStorage(stream=io.BytesIO(b"\x89PNG\r\n\x1a\nfakeimage"), filename="../../../etc/passwd.png")
    saved_name = save_upload(traversal_png, dest_dir)
    assert not saved_name.startswith("../")
    assert saved_name.endswith(".png")
    assert os.path.exists(os.path.join(dest_dir, saved_name))

    # 4. Valid PDF upload
    valid_pdf = FileStorage(stream=io.BytesIO(b"%PDF-1.4 valid pdf content"), filename="prescription.pdf")
    pdf_name = save_upload(valid_pdf, dest_dir)
    assert pdf_name.endswith(".pdf")
    assert os.path.exists(os.path.join(dest_dir, pdf_name))

    # 5. Valid JPEG upload
    valid_jpg = FileStorage(stream=io.BytesIO(b"\xff\xd8\xff\xe0valid jpeg binary data"), filename="photo.jpg")
    jpg_name = save_upload(valid_jpg, dest_dir)
    assert jpg_name.endswith(".jpg")
    assert os.path.exists(os.path.join(dest_dir, jpg_name))
