
import requests
from bs4 import BeautifulSoup
sample_carURL = "https://www.southdaytontoyota.com/inventory/new-2025-toyota-camry-se-fwd-se-4t1daack6su639234/?utm_source=dealerx&utm_medium=cpc&utm_source_platform=googleads&utm_campaign=dealerx_vla_new&store=SDT%20-%2034144&gad_source=1"
# Fetch and parse the page
response = requests.get(sample_carURL)
soup = BeautifulSoup(response.content, 'html.parser')
print(soup.prettify())
# Find the main content container
content_div = soup.find('div', class_='article--viewer_content')
if content_div:
    for para in content_div.find_all('p'):
        print(para.text.strip())
else:
    print("No article content found.")

'''import llm_assisted_optimization.scripts.extract_text_playwright as webscrape
sample_carURL = "https://www.carvana.com/vehicle/3600893?refSource=srp"

html = webscrape.fetch_page(sample_carURL)
visible_text = webscrape.extract_visible_text(html)


print(visible_text)  # Print the first 1000 characters of the visible text
'''

