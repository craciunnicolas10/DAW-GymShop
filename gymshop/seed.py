"""Demo data: categories, brands, products and two accounts.

admin@gymshop.test  / Admin123!
client@gymshop.test / Client123!
"""

from datetime import datetime

from .extensions import db
from .models import Brand, Category, Order, OrderItem, Product, Role, User

CATEGORIES = [
    ("Creatină", "creatina", "Creatină monohidrat și creatină micronizată pentru forță și putere."),
    ("Proteine", "proteine", "Proteine din zer, izolate și vegane pentru recuperare și masă musculară."),
    ("Pre-Workout", "pre-workout", "Formule cu cofeină, beta-alanină și citrulină pentru antrenamente intense."),
    ("Aminoacizi", "aminoacizi", "BCAA, EAA și glutamină pentru recuperare."),
    ("Vitamine și minerale", "vitamine-si-minerale", "Multivitamine, magneziu, zinc și omega-3."),
]

BRANDS = [
    ("IronCore Nutrition", "România"),
    ("PureForm Labs", "Germania"),
    ("TitanFuel", "SUA"),
    ("NordStrength", "Suedia"),
]

# (category slug, brand, name, slug, description, price, stock, grams, servings)
PRODUCTS = [
    (
        "creatina",
        "IronCore Nutrition",
        "Creatină Monohidrat 300g",
        "creatina-monohidrat-300g",
        "Creatină monohidrat pură, micronizată, fără aditivi. 5g pe zi susțin creșterea forței și a performanței "
        "la eforturi scurte și intense.",
        89.99,
        50,
        300,
        60,
    ),
    (
        "creatina",
        "PureForm Labs",
        "Creatină Creapure 500g",
        "creatina-creapure-500g",
        "Creatină monohidrat Creapure® produsă în Germania, puritate de 99,9%. Se dizolvă ușor în apă "
        "sau în shake-ul proteic.",
        149.99,
        35,
        500,
        100,
    ),
    (
        "creatina",
        "TitanFuel",
        "Creatină HCl Capsule",
        "creatina-hcl-capsule",
        "Creatină hidroclorică în capsule, absorbție rapidă și fără balonare. Ideală pentru cei care preferă "
        "capsulele.",
        119.50,
        20,
        180,
        90,
    ),
    (
        "proteine",
        "IronCore Nutrition",
        "Whey Protein Ciocolată 2kg",
        "whey-protein-ciocolata-2kg",
        "Concentrat de proteină din zer cu 24g proteină pe porție și gust intens de ciocolată. Perfectă după "
        "antrenament.",
        219.99,
        40,
        2000,
        66,
    ),
    (
        "proteine",
        "NordStrength",
        "Whey Isolate Vanilie 1kg",
        "whey-isolate-vanilie-1kg",
        "Izolat de proteină din zer cu peste 90% proteină, aproape fără lactoză și grăsimi. Gust de vanilie bourbon.",
        189.00,
        25,
        1000,
        33,
    ),
    (
        "proteine",
        "PureForm Labs",
        "Proteină Vegană Mix 750g",
        "proteina-vegana-mix-750g",
        "Amestec de proteină din mazăre și orez brun, profil complet de aminoacizi, potrivit pentru dietele vegane.",
        139.99,
        18,
        750,
        25,
    ),
    (
        "pre-workout",
        "TitanFuel",
        "Pre-Workout Blast Fructe de pădure",
        "pre-workout-blast-fructe-de-padure",
        "Formulă pre-antrenament cu 200mg cofeină, beta-alanină și L-citrulină pentru energie, focus și pump.",
        129.99,
        30,
        390,
        30,
    ),
    (
        "pre-workout",
        "NordStrength",
        "Pump Fără Stimulente",
        "pump-fara-stimulente",
        "Pre-workout fără cofeină, cu citrulină malat și nitrați din sfeclă. Potrivit pentru antrenamentele de seară.",
        109.99,
        0,
        350,
        25,
    ),
    (
        "aminoacizi",
        "IronCore Nutrition",
        "BCAA 2:1:1 Lămâie 400g",
        "bcaa-211-lamaie-400g",
        "Aminoacizi cu catenă ramificată în raport 2:1:1, cu electroliți. Gust răcoritor de lămâie.",
        99.99,
        45,
        400,
        40,
    ),
    (
        "aminoacizi",
        "PureForm Labs",
        "EAA Complex Mango",
        "eaa-complex-mango",
        "Toți cei 9 aminoacizi esențiali într-o formulă cu absorbție rapidă, ideală în timpul antrenamentului.",
        114.99,
        22,
        300,
        30,
    ),
    (
        "vitamine-si-minerale",
        "NordStrength",
        "Magneziu Bisglicinat 120 Capsule",
        "magneziu-bisglicinat-120-capsule",
        "Magneziu chelat cu biodisponibilitate ridicată, sprijină funcția musculară și reduce oboseala.",
        59.99,
        60,
        150,
        120,
    ),
    (
        "vitamine-si-minerale",
        "TitanFuel",
        "Omega-3 Ulei de Pește 90 Capsule",
        "omega-3-ulei-de-peste-90-capsule",
        "Ulei de pește purificat cu EPA și DHA, susține sănătatea inimii și a articulațiilor.",
        69.99,
        38,
        140,
        90,
    ),
]


def seed_database():
    admin_role = Role(name=Role.ADMIN)
    customer_role = Role(name=Role.CUSTOMER)

    admin = User(full_name="Administrator GymShop", email="admin@gymshop.test", role=admin_role)
    admin.set_password("Admin123!")
    customer = User(full_name="Andrei Popescu", email="client@gymshop.test", role=customer_role)
    customer.set_password("Client123!")

    categories = {slug: Category(name=name, slug=slug, description=text) for name, slug, text in CATEGORIES}
    brands = {name: Brand(name=name, country=country) for name, country in BRANDS}

    products = {}
    for category_slug, brand, name, slug, text, price, stock, grams, servings in PRODUCTS:
        products[slug] = Product(
            category=categories[category_slug],
            brand=brands[brand],
            name=name,
            slug=slug,
            description=text,
            price=price,
            stock=stock,
            weight_grams=grams,
            servings=servings,
            image_path=f"images/products/{slug}.svg",
        )

    delivered_order = Order(
        user=customer,
        status="delivered",
        shipping_address="Str. Exemplu nr. 10, București",
        phone="0712345678",
        created_at=datetime(2026, 10, 2, 14, 25),
    )
    delivered_order.items = [
        OrderItem(product=products["creatina-monohidrat-300g"], quantity=2, unit_price=89.99),
        OrderItem(product=products["whey-protein-ciocolata-2kg"], quantity=1, unit_price=219.99),
    ]

    db.session.add_all([admin, customer, *categories.values(), *brands.values(), *products.values()])
    db.session.add(delivered_order)
    db.session.commit()
