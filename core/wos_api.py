import requests
import json
import urllib.parse
from typing import Dict, Any, Optional

class WebOfScienceAPI:
    """
    Client for Clarivate's Web of Science API Expanded.
    """
    BASE_URL = "https://wos-api.clarivate.com/api/wos"

    def __init__(self, api_key: str):
        self.api_key = api_key
        self.headers = {
            "X-ApiKey": self.api_key,
            "Accept": "application/json"
        }

    def search(self, query: str, count: int = 10, first_record: int = 1) -> Dict[str, Any]:
        """
        Search Web of Science Expanded API.
        
        Args:
            query: The advanced search query (e.g., 'AU=Smith AND PY=2023')
            count: Number of records to return (1-100)
            first_record: The first record to return (for pagination)
            
        Returns:
            JSON response from the API
        """
        params = {
            "databaseId": "WOS",
            "usrQuery": query,
            "count": count,
            "firstRecord": first_record
        }
        
        query_string = urllib.parse.urlencode(params)
        url = f"{self.BASE_URL}?{query_string}"
        
        response = requests.get(url, headers=self.headers)
        
        if response.status_code != 200:
            print(f"Error {response.status_code}: {response.text}")
            response.raise_for_status()
            
        return response.json()

    def get_record(self, uid: str) -> Dict[str, Any]:
        """
        Retrieve a specific record by its Unique Identifier (UID).
        """
        url = f"{self.BASE_URL}/id/{uid}"
        params = {
            "databaseId": "WOS",
            "count": 1,
            "firstRecord": 1
        }
        query_string = urllib.parse.urlencode(params)
        full_url = f"{url}?{query_string}"
        
        response = requests.get(full_url, headers=self.headers)
        
        if response.status_code != 200:
            print(f"Error {response.status_code}: {response.text}")
            response.raise_for_status()
            
        return response.json()
