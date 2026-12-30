from io import BytesIO
from pathlib import PurePosixPath
from zipfile import ZipFile, BadZipFile

MAX_EXPANDED_SIZE = 200 * 1024 * 1024
MAX_ENTRY_SIZE = 100 * 1024 * 1024
MAX_ARCHIVE_ENTRIES = 5000


def validate_excel_archive(content):
    try:
        with ZipFile(BytesIO(content)) as archive:
            entries = archive.infolist()

            if len(entries) > MAX_ARCHIVE_ENTRIES:
                raise ValueError("Excel contains too many archive entries.")

            total_size = 0
            seen = set()

            for entry in entries:
                name = entry.filename.replace(chr(92), "/")
                path = PurePosixPath(name)

                if path.is_absolute() or ".." in path.parts or ":" in name:
                    raise ValueError("Excel contains an unsafe archive path.")

                if name in seen:
                    raise ValueError("Excel contains duplicate archive entries.")

                seen.add(name)

                if entry.flag_bits & 1:
                    raise ValueError("Encrypted Excel files are unsupported.")

                if entry.file_size > MAX_ENTRY_SIZE:
                    raise ValueError("Excel archive entry exceeds the safety limit.")

                total_size += entry.file_size

                if total_size > MAX_EXPANDED_SIZE:
                    raise ValueError("Expanded Excel exceeds the safety limit.")

            required = {"[Content_Types].xml", "xl/workbook.xml"}

            if not required.issubset(seen):
                raise ValueError("Invalid XLSX workbook structure.")

    except BadZipFile as error:
        raise ValueError("Invalid or corrupted Excel file.") from error

    return True
