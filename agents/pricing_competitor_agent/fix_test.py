from src.common.gcs_utils import generate_post_policy
import requests
import os

os.environ["UPLOAD_BUCKET"] = "placeholder-project-bucket"
policy = generate_post_policy("test.csv")
data = policy["fields"].copy()
data["Content-Type"] = "text/csv"
data["success_action_status"] = "201"

resp = requests.post(policy["url"], data=data, files={"file": ("test.csv", b"a,b", "text/csv")})
print("STATUS:", resp.status_code)
print("BODY:", resp.text)
