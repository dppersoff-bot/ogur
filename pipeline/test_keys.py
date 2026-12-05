import os
from dotenv import load_dotenv
load_dotenv(os.path.join(os.path.dirname(__file__), "..", ".env"), override=True)
for k in ["MISTRAL_API_KEY", "LANGFUSE_PUBLIC_KEY", "LANGFUSE_SECRET_KEY", "LANGFUSE_HOST", "LANGFUSE_BASE_URL"]:
    v = os.getenv(k) or ""
    print(k, "->", (v[:6] + "..." + f" ({len(v)} car.)") if "KEY" in k and v else v or "vide",
          "| espaces/guillemets!" if v != v.strip().strip('"').strip("'") else "")
from langfuse import get_client
print("langfuse auth:", get_client().auth_check())
from mistralai.client import Mistral
c = Mistral(api_key=os.environ["MISTRAL_API_KEY"].strip().strip('"'))
ids = [m.id for m in c.models.list().data]
print("mistral modeles large:", [i for i in ids if "large" in i])
