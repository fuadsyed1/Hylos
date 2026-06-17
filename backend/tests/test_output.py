from outputs.output_service import save_output, get_outputs_by_project, get_output_by_id

user_id = 1
project_id = 1

table_data = [
    {"x": 1, "y": 5},
    {"x": 2, "y": 10},
    {"x": 3, "y": 15}
]

created = save_output(project_id, user_id, "test_output", table_data)
print("SAVE OUTPUT:", created)

outputs = get_outputs_by_project(project_id, user_id)
print("PROJECT OUTPUTS:", outputs)

if created["success"]:
    output_id = created["output"]["id"]
    output = get_output_by_id(output_id, project_id, user_id)
    print("GET OUTPUT:", output)