import asyncio
from unittest.mock import MagicMock, patch

# Simplified logic from app.py for testing
async def simulate_fetch_logic(is_book_series, target_end, target_start, mock_counts_dict):
    gap_tolerance = 10 if is_book_series else 5
    search_cutoff = max(target_start - 5, target_end - 50)
    
    counts = []
    # Search loop (Descending)
    for year in range(target_end, search_cutoff - 1, -1):
        count = mock_counts_dict.get(year, 0)
        # In real app, we fetch citation sample too, but here we just need count
        counts.append({"year": year, "count": count})
        
        # Stop if we hit gap_tolerance years of 0s in the past
        if len(counts) >= gap_tolerance:
            recent_window = [c.get('count', 0) for c in counts[-gap_tolerance:]]
            if all(v == 0 for v in recent_window):
                break
                
    # Elegance - Trim leading zeros (the oldest years found)
    while len(counts) > 1 and counts[-1].get('count', 0) == 0:
        counts.pop()
        
    return counts

async def main():
    print("--- Test 1: Journal with 6-year gap (Should break) ---")
    # Simulation: 2025:10, 2024:0, 2023:0, 2022:0, 2021:0, 2020:0, 2019:5
    # Gap from 2024 to 2020 is 5 years. If gap_tolerance is 5, it should break after 2020.
    mock_data = {2025: 10, 2024: 0, 2023: 0, 2022: 0, 2021: 0, 2020: 0, 2019: 5}
    res = await simulate_fetch_logic(False, 2025, 2000, mock_data)
    years = [r['year'] for r in res]
    # Expect: [2025, 2024, 2023, 2022, 2021, 2020] then trimmed zeros -> [2025]
    # Wait, the trimming removes trailing zeros from the list [2025, 0, 0, 0, 0, 0].
    # So it should result in [2025]
    print(f"Result Years: {years}")
    assert years == [2025], f"Expected [2025], got {years}"

    print("\n--- Test 2: Book Series with 6-year gap (Should NOT break) ---")
    # Gap tolerance is 10. Should catch 2019.
    res = await simulate_fetch_logic(True, 2025, 2000, mock_data)
    years = [r['year'] for r in res]
    # Expect: [2025, 2024, 2023, 2022, 2021, 2020, 2019]
    print(f"Result Years: {years}")
    assert 2019 in years, "Book series should have caught 2019"

    print("\n--- Test 3: Elegance Trimming ---")
    # 2025:10, 2024:5, 2023:0, 2022:0
    mock_data_2 = {2025: 10, 2024: 5, 2023: 0, 2022: 0}
    res = await simulate_fetch_logic(False, 2025, 2020, mock_data_2)
    years = [r['year'] for r in res]
    counts = [r['count'] for r in res]
    print(f"Years: {years}, Counts: {counts}")
    assert years == [2025, 2024], f"Expected [2025, 2024], got {years}"
    assert counts == [10, 5]

    print("\n--- Test 4: Search Cutoff ---")
    # target_start is 2010. search_cutoff = max(2010-5, 2025-50) = 2005.
    # It should not go to 1998 if target_start is 2010.
    res = await simulate_fetch_logic(False, 2025, 2010, {})
    years = [r['year'] for r in res]
    print(f"Oldest year found: {years[-1] if years else 'None'}")
    assert (years[-1] if years else 2025) >= 2005

    print("\n✅ All tests passed!")

if __name__ == "__main__":
    asyncio.run(main())
