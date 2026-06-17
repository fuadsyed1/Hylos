from projects.project_service import create_project, get_projects_by_user, get_project_by_id

user_id = 1
project_name = "Test Project"

created = create_project(user_id, project_name)
print("CREATE PROJECT:", created)

projects = get_projects_by_user(user_id)
print("USER PROJECTS:", projects)

if created["success"]:
    project_id = created["project"]["id"]
    project = get_project_by_id(project_id, user_id)
    print("GET PROJECT:", project)