"""Read only required columns from four Kaggle files. Raw files stay under data/."""
import csv
import hashlib
from io import BytesIO
from pathlib import Path
from urllib.request import Request, urlopen
from zipfile import ZipFile

ROOT = Path(__file__).resolve().parent
BASE = "https://api.kaggle.com/v1/datasets/download/olistbr/brazilian-ecommerce/"
INPUTS = {
    "customers": ("olist_customers_dataset.csv", "983a422239e1712ded753b3bf9ecf47dc73f144d306029dcfa99e70a226883d2"),
    "items": ("olist_order_items_dataset.csv", "0bc4d068c4fe38cbb01bd90e8746e3c613fe7b4baef75fab7b0e329701c3e279"),
    "reviews": ("olist_order_reviews_dataset.csv", "012b61c7593e34f51fa614efdf802b9c7056ce6aae5307ddb93236e7cfc797d7"),
    "orders": ("olist_orders_dataset.csv", "8df58ef3d2d7e9944010f7beecd9b75367f5588ec6e3c91cec19ae3345ef9ecf"),
}


def source(name):
    filename, sha = INPUTS[name]
    path = ROOT / "data" / filename
    if path.exists():
        if hashlib.sha256(path.read_bytes()).hexdigest() != sha:
            raise ValueError(f"Check local Kaggle v2 file: {filename}")
        return path
    path.parent.mkdir(exist_ok=True)
    req = Request(BASE + filename + "?datasetVersionNumber=2",
                  headers={"User-Agent": "Python/3 public-data-reproduction"})
    with urlopen(req, timeout=120) as stream:
        with ZipFile(BytesIO(stream.read())) as z:
            data = z.read(filename)
    if hashlib.sha256(data).hexdigest() != sha:
        raise ValueError(f"Unexpected Kaggle release: {filename}")
    path.write_bytes(data)
    return path


def input_rows(name, fields):
    with source(name).open(encoding="utf-8-sig", newline="") as f:
        rows = csv.DictReader(f)
        if not set(fields).issubset(rows.fieldnames):
            raise ValueError("Unexpected CSV schema.")
        for row in rows:
            yield tuple(row[k] or None for k in fields)


if __name__ == "__main__":
    for key in INPUTS:
        print(source(key).name, "verified")
