import urllib.request
import json
import urllib.parse

def run_demo():
    print("=== 1. SEARCHING FOR 'УЗИ' (Suggest) ===")
    q = urllib.parse.quote("УЗИ")
    url_suggest = f"http://localhost:8000/api/services/suggest?q={q}&limit=1"
    
    try:
        resp = urllib.request.urlopen(url_suggest)
        suggest_data = json.loads(resp.read().decode('utf-8'))
        
        if not suggest_data:
            print("No suggestions found!")
            return
            
        top_service = suggest_data[0]
        service_id = top_service['id']
        service_name = top_service['name_ru']
        print(f"-> Found: '{service_name}' (ID: {service_id})")
        print(f"-> Score: {top_service['score']}%\n")
        
        print(f"=== 2. FETCHING PRICES FOR '{service_name}' (Search) ===")
        url_search = f"http://localhost:8000/api/search?service_id={service_id}"
        resp_search = urllib.request.urlopen(url_search)
        search_data = json.loads(resp_search.read().decode('utf-8'))
        
        stats = search_data.get('stats', {})
        print("Market Stats:")
        print(f"  Min Price: {stats.get('min_price')} KZT")
        print(f"  Max Price: {stats.get('max_price')} KZT")
        print(f"  Median:    {stats.get('median_price')} KZT\n")
        
        print("Prices by Clinic:")
        for res in search_data.get('results', []):
            clinic = res.get('clinic', {})
            price = res.get('price', {})
            
            cheap_flag = "⭐ BEST DEAL!" if price.get('is_cheapest') else ""
            savings = price.get('savings_vs_median')
            sav_text = f"(Saves {savings} KZT vs median)" if savings and savings > 0 else ""
            
            print(f"  - {clinic.get('name', 'Unknown')}: {price.get('price_kzt')} KZT {cheap_flag} {sav_text}")
            print(f"      Matched as: '{price.get('raw_name')}' (Freshness: {price.get('freshness')})")
            
    except Exception as e:
        print("Error connecting to API:", e)

if __name__ == "__main__":
    run_demo()
