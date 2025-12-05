# IDEEZA Analytics Demo

This project is a small Django backend demonstrating analytics APIs using the Django ORM in a functional style

## Setup

> This project is tested using python 3.12.10 and uses newer type hinting/annotations 


```bash
python -m venv venv
source venv/bin/activate  # or venv\Scripts\activate.bat on Windows

pip install -r requirements.txt

python manage.py migrate
python manage.py seed_fake_blogs
python manage.py runserver
```

APIs:

- `/api/v1/analytics/blog-views/`
- `/api/v1/analytics/top/`
- `/api/v1/analytics/performance/`

example usage endpoint
- `localhost:8000/api/v1/analytics/performance?filters=not:eq:blog__country__code:US`

# Misc

> SQLite is used for convenience 
