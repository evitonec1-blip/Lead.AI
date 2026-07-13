from app.models import SearchFilters
from app.search.natural_language_filter import parse_query

def test_parse():
    f = parse_query("Restaurants in Paris with outdated websites")
    assert "restaurant" in f.business_type.lower()
    assert f.city == "Paris" or f.country is not None or f.city is not None

def test_filters():
    f = SearchFilters(business_type="Dentists", city="Sousse", country="Tunisia", radius_km=10, num_leads=50)
    assert f.get_location_query() == "Sousse, Tunisia"

if __name__ == "__main__":
    test_parse()
    test_filters()
    print("Tests passed")
