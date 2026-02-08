from django.shortcuts import render, redirect
import os
from dotenv import load_dotenv, find_dotenv

# Try to locate a .env file. `find_dotenv()` may not find a .env nested under
# diet_project/diet_project, so also try a likely path relative to this file.
env_path = find_dotenv()
if env_path:
    load_dotenv(env_path)
else:
    # candidate path: <repo>/diet_project/diet_project/.env
    candidate = os.path.normpath(os.path.join(os.path.dirname(__file__), "..", "diet_project", ".env"))
    if os.path.exists(candidate):
        load_dotenv(candidate)
    else:
        # final fallback: attempt to load any .env in current working directory
        load_dotenv()

def get_genai_client():
    """Return a configured genai.Client or None if credentials are missing.

    Prefer `GENAI_API_KEY` or `GOOGLE_API_KEY`. Alternatively, set
    `USE_VERTEXAI=1`, `GOOGLE_CLOUD_PROJECT` and `GOOGLE_CLOUD_LOCATION`.
    This function avoids raising at import time so the Django server can start
    even when credentials are not configured.
    """
    try:
        # import here so Django can start even if the package isn't installed
        from google import genai
    except Exception:
        return None

    API_KEY = (
        os.getenv("GENAI_API_KEY")
        or os.getenv("GOOGLE_API_KEY")
        or os.getenv("GEMINI_API_KEY")
    )
    if API_KEY:
        return genai.Client(api_key=API_KEY)

    use_vertex = os.getenv("USE_VERTEXAI", "").lower() in ("1", "true", "yes")
    project = os.getenv("GOOGLE_CLOUD_PROJECT")
    location = os.getenv("GOOGLE_CLOUD_LOCATION")
    if use_vertex and project and location:
        return genai.Client(vertexai=True, project=project, location=location)

    return None

output = "Hello"
# Create your views here.
def user_input_ui(request):
    return render(request, "index.html")

def show_output(request):
    return render(request, "output.html", {'output_text': output})

def process_input(request):
    # input_data = request.POST.get()
    user_data = {
        'user_name' : request.POST.get('name'),
        'age' : request.POST.get('age'),
        'current_weight' : request.POST.get('current_weight'),
        'target_weight' : request.POST.get('target_weight'),
        'prev_medical_history' :  request.POST.get('prev_medical_history'),
    }
    user_prompt = f"""
    You are a expert dietition, you are responsible to suggest a proper diet to the user based on theier input 
    input is given as below in a dictionary 
    ----------
    {user_data}
    ----------
    return output in a structured HTML format with proper headings, subheadings and bullet points and tables with inline styles.
    """ 
    
    client = get_genai_client()
    if not client:
        error_msg = (
            "GenAI client not configured. Set GENAI_API_KEY (or GOOGLE_API_KEY), or "
            "enable Vertex AI with USE_VERTEXAI=1 and set GOOGLE_CLOUD_PROJECT and GOOGLE_CLOUD_LOCATION."
        )
        return render(request, "output.html", {"output_text": error_msg})

    response = client.models.generate_content(model="gemini-flash-lite-latest", contents=user_prompt)
    output = response.text
    output = output.replace('```html','').replace('```','')
    # print(user_prompt)
    return render(request, "output.html", {'output_text': output})
