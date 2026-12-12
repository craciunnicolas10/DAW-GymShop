"""Entry point.

    flask --app run init-db     create the database with demo data
    flask --app run run --debug start the site on http://127.0.0.1:5000

On the hosting server the WSGI file imports `app` from this module.
"""

from gymshop import create_app

app = create_app()

if __name__ == "__main__":
    app.run(debug=True)
