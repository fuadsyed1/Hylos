from pathlib import Path

from datasets.dataset_service import register_dataset, get_datasets_by_project, get_dataset_by_id

user_id = 1
project_id = 1

test_file = Path("tests/sample_dataset.csv")

test_file.write_text(
    "x,y\n1,5\n2,10\n3,15\n",
    encoding="utf-8"
)

created = register_dataset(project_id, user_id, str(test_file))
print("REGISTER DATASET:", created)

datasets = get_datasets_by_project(project_id, user_id)
print("PROJECT DATASETS:", datasets)

if created["success"]:
    dataset_id = created["dataset"]["id"]
    dataset = get_dataset_by_id(dataset_id, project_id, user_id)
    print("GET DATASET:", dataset)