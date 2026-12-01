#import necessary libraries
import re
import json
from collections import defaultdict
from typing import Dict, List, Set
import pandas as pd #necessary to read excel file
import requests
from bs4 import BeautifulSoup
import csv
from urllib.parse import urljoin, urlparse, urldefrag
import os
from collections import Counter
from collections import deque

#------ README ------
#This program contains a very basic web crawler, inverted index, and search engine
#Most of the parameters are set as recomended but CAN be modified if you so choose
#Please use caution when crawling unknown / large numbers of sites
#A recommended starting URL and Class List will be provided when the program is run

#The following libraries are not native to Python and must be installed in your PCs terminal to run this program
#The name of the necessary libraries will be followed by the command line used to install them:
#pandas --- pip install pandas
#requests --- pip install requests
#bs4 --- pip intall beautifulsoup4
#--------------------
   
#Used logic from https://www.searchenginebasics.dev/build/build-a-search-engine/
#with modifications to accomodate CSV files and custom user inputs. 

#===========================
#=====Web Crawler Logic=====
#===========================

#define crawler loop:
def scrape_website(url, selected_classes):
#define variables / tables
    
    max_page = 30 #change number to crawl more / less pages
    output = [] #stores extracted data
    class_count = Counter() 
    visited = set() #stores visited URLs

    #page visiting logic:
    to_visit = deque([url])

    #HTTP session:
    session = requests.Session()
    session.headers.update({
        "User-Agent": "Mozilla/5.0 (compatible; EducationalCrawler/1.0)"
    })

    #---start crawler loop---
    while to_visit and len(visited) < max_page:
        url = to_visit.popleft()

        if url in visited:
            continue
        try:
                
            #Step 1 ---check whether request suceeds, cancel if time is high---
            response = session.get(url, timeout=10)
            response.raise_for_status()
            visited.add(url) #marks page as visited

            #Step 2 ---define HTML parser and extract links---
            soup = BeautifulSoup(response.content, "html.parser")
            print("Scraping:", url)

            #Step 3 ---define extracted links---
            new_link = [a['href'] for a in soup.find_all("a", href=True)]

            #Step 4 ---join relative links, check for duplicates, and move new links into visit queue---
            for link in new_link:
                abs_url = urljoin(url,link)

                #---Limiter: makes sure that crawler does not leave starting site
                #---Removing this will allow the crawler to follow any link, may flag bot checkers
                #---Use caution if intending to remove:
                if urlparse(abs_url).netloc == urlparse(start_url).netloc:
                
                    if abs_url not in visited and abs_url not in to_visit:
                        to_visit.append(abs_url)

            #Step 5 ---extract HTML tags by pulling class data---
            for tag in soup.find_all(class_=True):
                classes = tag.get("class", [])
                
                for class_name in classes:
                    class_count[class_name] += 1
                 
            #Step 6 ---use classes to extract element / text data---
                for class_name in classes:
                    if (
                        selected_classes is not None
                        and class_name not in selected_classes
                    ):
                        continue
                    
                    text = tag.get_text(
                        " ",
                        strip=True
                    )

                    if text:

                        output.append({
                            "URL": url,
                            "HTML Class": class_name,
                            "Extracted Data": text
                        })
                        
            #Step 7 ---account for errors extracting data---
        except requests.RequestException as error:
            print(f"Error scraping {url}: {error}")
            continue

                      
    #Step 8 ---end crawler loop
    session.close()
    return output, class_count, visited

#variables - change to vary crawler outputs
print ("Web crawler initiated - Welcome!")
print ("For testing purposes, use this testing site: https://webscraper.io/test-sites/pagination/")
start_url = input("\nInput starting URL: ").strip().strip('"').strip("'")
#determines starting page
#Page for testing web-crawlers: "https://webscraper.io/test-sites/pagination/"

#None will discover all classes, specifiying will narrow extracted class data
#format as a list, such as:["title", "price", "description"]
print(" ")
print("Example class list: card, card-text, card-title, availability, description, price, image")
class_input = input("\nInput desired HTML classes (None will return all): ").strip()
if class_input.lower() == "none" or not class_input:
    selected_classes = None
else:
    selected_classes = [item.strip() for item in class_input.split(",")]
    
#example lists:
#List 1 (general) ["title", "price", "description", "card", "body", "badge"]
#List 2 (specific to test site) ["card", "card-text", "card-title", "availability", "description", "price", "image"]

#run the crawler:
output, class_count, visited = scrape_website(
    start_url,
    selected_classes
)

#merge identical text (original outputs can contain 1000s of rows)
merged_output = {}

for item in output:
    text = " ".join(
        item["Extracted Data"].split()
    )

    if text not in merged_output:

        merged_output[text] = {
            "URL": item["URL"],
            "HTML Class": set(),
            "Extracted Data": text
        }

    merged_output[text]["HTML Class"].add(item["HTML Class"])

#convert results back into a list
output = []

for item in merged_output.values():

    output.append({
        "URL": item["URL"],
        "HTML Class": ", ".join(sorted(item["HTML Class"])),
        "Extracted Data": item["Extracted Data"]
    })
  
#export data to CSV file (Excel)
with open("website_data.csv", "w", newline="", encoding="utf-8-sig") as file:
    fieldname = [
        "URL",
        "HTML Class",
        "Extracted Data",
    ]

    writer = csv.DictWriter(
        file,
        fieldnames=fieldname
    )
    
    writer.writeheader()
    writer.writerows(output)
    
#==============================
#=====Inverted Index Logic=====
#==============================
    
#load Excel file into python
ex = pd.read_csv("website_data.csv")

#transfer CSV lines into corpus
corpus = {
    i: row for i, row in enumerate(ex.astype(str).values.tolist(),start=1)
}

#display load status
print(f"Loaded {len(corpus)} documents into corpus.")

#Choose stop words that will NOT be made into tokens:
Stop_Words = {"a", "about", "an", "and", "are", "as", "at", "be", "by",
    "in", "is", "it", "of", "on", "or", "that", "the", "this", "to"
    }

#define tokenization function
def tokenize(text: str) -> List[str]:
    if pd.isna(text):
        return[]
    text = str(text).lower()
    raw_tokens = re.findall(r'\b\w+\b', text)
    return [token for token in raw_tokens if token not in Stop_Words] #normalizes text into lowercase tokens

class InvertedIndex:
    #tokenize all text columns
    df = ex.copy()
    for col in df.select_dtypes(include=["object", "string"]).columns:
        df[col] = df[col].apply(tokenize)

    #map tokens to postings
    basic_index: Dict[str, Set[int]] = defaultdict(set)
    for doc_id, row in corpus.items():
        text = " ".join(row) #combine columns into text string
        tokens = tokenize(text)
        for word in tokens:
            basic_index[word].add(doc_id)
            
    print("Indexed terms count:", len(basic_index))
    
    #define basic querying function (single terms)
    @staticmethod
    def search_term(index: Dict[str, Set[int]], term: str) -> Set[int]:
        tokens = tokenize(term)
        if not tokens:
            return set()
        clean_term = tokens[0]
        return index.get(clean_term, set())
      
    #save inverted index to disk as JSON file
    @staticmethod
    def save_index(filepath: str, documents: Dict[int, List[str]],
                   index: Dict[str, Set[int]]) -> None:
        data = {"documents": documents, "index": {
            term:sorted(list(postings))
            for term, postings in index.items()
            }}
        with open(filepath, "w", encoding="utf-8") as f:
            json.dump(data, f, indent=2)
        print("Index successfully saved")

    #load index and data stores from disk          
    @classmethod
    def load_index(cls, filepath:str):
        with open(filepath, "r", encoding="utf-8") as f:
            data = json.load(f)
        docs = {int(k): v for k, v in data["documents"].items()}
        loaded_idx = defaultdict(set)
        for term, postings in data["index"].items():
            loaded_idx[term] = set(postings)
        return docs, loaded_idx

InvertedIndex.save_index("search_index.json", corpus, InvertedIndex.basic_index)
loaded_docs, loaded_idx = InvertedIndex.load_index("search_index.json")

#================================
#=====Search Interface Logic=====
#================================

#create search interface for use in IDLE
def search_repl(index: dict[str, set[int]], corpus: dict[str, str]) -> None:
    print("\n--- Search Engine Online. Type 'exit' to quit. ---")
    while True:
        try:
            query = input("\nSearch: ").strip()
            if not query or query.lower() == "exit":
                print("Search engine closed.") 
                break
            tokens = tokenize(query)
            results = set()
            
            #search inverted index 
            for token in tokens:
                matching_docs = index.get(token, set())
                results.update(matching_docs)
                
            if not results:
                print("No matching documents found.")
                continue
            
            print(f"\nFound {len(results)} results:")

            #retrieve document information
            for doc_id in sorted(results):
                document = corpus[doc_id]

                #return URL, HTML Class, and Extracted Data from CSV file
                url = document[0]
                html_class = document[1]
                extracted_data = document[2]

                print(f"Document ID: {doc_id}")
                print(f"HTML Class: {html_class}")
                print (f"Extracted Data: {extracted_data}")
                print(f"URL: {url}")
                print("-" * 70)
                
        except (KeyboardInterrupt, EOFError):
            print("\nSearch engine closed.")
            break

#Run the Query Interface
search_repl(loaded_idx, loaded_docs)



