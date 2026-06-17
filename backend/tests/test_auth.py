from auth.auth_service import create_user, login_user, get_user_by_id

username = "testuser"
email = "test@example.com"
password = "1234"

created = create_user(username, email, password)
print("CREATE:", created)

logged_in = login_user(username, password)
print("LOGIN:", logged_in)

if logged_in["success"]:
    user_id = logged_in["user"]["id"]
    user = get_user_by_id(user_id)
    print("GET USER:", user)