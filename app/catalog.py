"""Grounded demo catalog. Pricing and claims are intentionally explicit."""
PRODUCTS = [
 {"id":"starter","name":"Launch CRM","price":19,"billing":"per user / month","category":"CRM","description":"Simple contact management, deal pipeline and task reminders for small teams.","best_for":"solo founders and teams of 1-5","features":["Contact and company records","Visual deal pipeline","Task reminders"],"limitations":["No advanced workflow automation","No dedicated account manager"]},
 {"id":"growth","name":"Growth Suite","price":49,"billing":"per user / month","category":"Sales platform","description":"A shared sales workspace with pipeline analytics, email templates and team reporting.","best_for":"growing sales teams of 5-25","features":["Everything in Launch CRM","Pipeline and activity analytics","Email templates","Team performance reports"],"limitations":["No custom integrations included","No enterprise SSO"]},
 {"id":"scale","name":"Scale Platform","price":99,"billing":"per user / month","category":"Sales platform","description":"Advanced permissions, API access and configurable workflows for larger sales operations.","best_for":"established teams of 25+","features":["Everything in Growth Suite","API access","Advanced permissions","Configurable workflows"],"limitations":["Implementation support is scoped separately"]}
]


def search_products(query, budget=None):
    q=(query or '').lower()
    tokens=set(q.split())
    ranked=[]
    for p in PRODUCTS:
        text=' '.join([p['name'],p['description'],p['best_for'],p['category'],*p['features']]).lower()
        score=sum(1 for t in tokens if len(t)>2 and t in text)
        if budget is not None and p['price'] <= budget: score += 2
        ranked.append((score,p))
    ranked.sort(key=lambda x:(x[0],-x[1]['price']), reverse=True)
    return [p for score,p in ranked[:2] if score>0] or [PRODUCTS[0]]


def get_product(product_id):
    return next((p for p in PRODUCTS if p['id']==product_id), None)
