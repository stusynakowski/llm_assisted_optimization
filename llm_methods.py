from google import genai
import dotenv
dotenv.load_dotenv()
# The client gets the API key from the environment variable `GEMINI_API_KEY`.
client = genai.Client()

response = client.models.generate_content(
    model="gemini-2.5-flash", contents="Explain how AI works in a few words"
)
print(response.text)



# simple #


# def select_supset(prompt,text_analyze)
    # analyze