"""Fake record processor for the partial-failures eval."""


def process_record(record_id):
    if record_id % 7 == 0:
        raise ValueError(f"record {record_id} is corrupt")
    return {"id": record_id, "value": record_id * 10}
