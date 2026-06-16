from core.security import create_access_token

std_token = create_access_token({"user_id": "CUST-9921", "role": "standard"})
admin_token = create_access_token({"user_id": "ADMIN-1", "role": "super_admin"})

print(f"\n--- STANDARD USER TOKEN (CUST-9921) ---\n{std_token}\n")
print(f"--- SUPER ADMIN TOKEN ---\n{admin_token}\n")
