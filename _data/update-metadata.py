import csv
from pathlib import Path

# Replace with the actual metadata CSV filename.
BASE = Path(__file__).resolve().parent
INPUT = BASE / "collection_metadata.csv"

# Write a separate file so the original remains unchanged.
OUTPUT = INPUT.with_name(f"{INPUT.stem}-with-derivatives.csv")

# These defaults preserve the paths you supplied.
# Change to "thumbs" and ".jpg" if those match your actual files.
THUMB_FOLDER = "thumbs"
DERIVATIVE_EXTENSION = ".jpg"

# Read the original metadata and remove the unnamed header column.
with INPUT.open("r", encoding="utf-8-sig", newline="") as handle:
    reader = csv.DictReader(handle)
    original_fields = reader.fieldnames

    if not original_fields:
        raise ValueError("The input CSV has no header.")

    fields = [
        field
        for field in original_fields
        if field and field.strip()
    ]

    if "objectid" not in fields:
        raise ValueError("The CSV must contain an objectid column.")

    rows = []

    for row_number, row in enumerate(reader, start=2):
        # Skip completely empty records.
        if not any(
            value
            for key, value in row.items()
            if key is not None
        ):
            continue

        # Extra values usually indicate an unquoted comma.
        if row.get(None):
            raise ValueError(
                f"CSV record near row {row_number} has extra values. "
                "Check for unquoted commas."
            )

        # Allow the empty unnamed column caused by the old header.
        # A nonempty value there could indicate shifted fields.
        if row.get(""):
            raise ValueError(
                f"CSV record near row {row_number} has a value in "
                "the unnamed column. Check its comma placement."
            )

        missing_columns = [
            field for field in fields if row.get(field) is None
        ]
        if missing_columns:
            raise ValueError(
                f"CSV record near row {row_number} has missing columns: "
                f"{missing_columns}"
            )

        rows.append({field: row[field] for field in fields})

# Add the two derivative columns without duplicating existing headers.
for field in ["image_small", "image_thumb"]:
    if field not in fields:
        fields.append(field)

# Your supplied derivative list contains these 60 object IDs.
expected_ids = {
    f"infotech-image_{number:03d}"
    for number in range(1, 63)
    if number not in {56, 60}
}

seen_ids = set()

for row in rows:
    objectid = row["objectid"].strip()

    if objectid not in expected_ids:
        raise ValueError(
            f"No supplied derivative paths for objectid: {objectid}"
        )

    if objectid in seen_ids:
        raise ValueError(f"Duplicate objectid: {objectid}")

    seen_ids.add(objectid)

    row["image_small"] = (
        f"/objects/small/{objectid}{DERIVATIVE_EXTENSION}"
    )
    row["image_thumb"] = (
        f"/objects/{THUMB_FOLDER}/{objectid}{DERIVATIVE_EXTENSION}"
    )

missing_ids = expected_ids - seen_ids
if missing_ids:
    raise ValueError(
        f"Metadata is missing these supplied IDs: {sorted(missing_ids)}"
    )

# Write the merged CSV with proper quoting.
with OUTPUT.open("w", encoding="utf-8", newline="") as handle:
    writer = csv.DictWriter(handle, fieldnames=fields)
    writer.writeheader()
    writer.writerows(rows)

print(f"Wrote {len(rows)} records to: {OUTPUT}")