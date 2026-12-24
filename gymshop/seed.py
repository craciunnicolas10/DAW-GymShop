"""Demo data: categories, brands, products and two accounts.

admin@gymshop.test  / Admin123!
client@gymshop.test / Client123!
"""

from datetime import datetime

from .extensions import db
from .models import Brand, Category, Order, OrderItem, Product, Role, User

CATEGORIES = [
    ("Creatine", "creatine", "Creatine monohydrate and micronized creatine for strength and power."),
    ("Protein", "protein", "Whey, isolate and vegan protein for recovery and muscle mass."),
    ("Pre-Workout", "pre-workout", "Formulas with caffeine, beta-alanine and citrulline for intense training."),
    ("Amino acids", "amino-acids", "BCAA, EAA and glutamine for recovery."),
    ("Vitamins and minerals", "vitamins-and-minerals", "Multivitamins, magnesium, zinc and omega-3."),
]

BRANDS = [
    ("IronCore Nutrition", "Romania"),
    ("PureForm Labs", "Germany"),
    ("TitanFuel", "USA"),
    ("NordStrength", "Sweden"),
]

# (category slug, brand, name, slug, description, price, stock, grams, servings)
PRODUCTS = [
    (
        "creatine",
        "IronCore Nutrition",
        "Creatine Monohydrate 300g",
        "creatine-monohydrate-300g",
        "Pure micronized creatine monohydrate, without additives. 5g per day supports strength and performance "
        "in short and intense efforts.",
        89.99,
        50,
        300,
        60,
    ),
    (
        "creatine",
        "PureForm Labs",
        "Creatine Creapure 500g",
        "creatine-creapure-500g",
        "Creapure® creatine monohydrate made in Germany, 99.9% purity. Dissolves easily in water "
        "or in your protein shake.",
        149.99,
        35,
        500,
        100,
    ),
    (
        "creatine",
        "TitanFuel",
        "Creatine HCl Capsules",
        "creatine-hcl-capsules",
        "Creatine hydrochloride in capsules, with fast absorption and no bloating. Ideal if you prefer capsules.",
        119.50,
        20,
        180,
        90,
    ),
    (
        "protein",
        "IronCore Nutrition",
        "Whey Protein Chocolate 2kg",
        "whey-protein-chocolate-2kg",
        "Whey protein concentrate with 24g of protein per serving and a rich chocolate taste. Perfect after training.",
        219.99,
        40,
        2000,
        66,
    ),
    (
        "protein",
        "NordStrength",
        "Whey Isolate Vanilla 1kg",
        "whey-isolate-vanilla-1kg",
        "Whey protein isolate with over 90% protein, almost no lactose or fat. Bourbon vanilla taste.",
        189.00,
        25,
        1000,
        33,
    ),
    (
        "protein",
        "PureForm Labs",
        "Vegan Protein Mix 750g",
        "vegan-protein-mix-750g",
        "Blend of pea and brown rice protein with a complete amino acid profile, suitable for vegan diets.",
        139.99,
        18,
        750,
        25,
    ),
    (
        "pre-workout",
        "TitanFuel",
        "Pre-Workout Blast Forest Fruits",
        "pre-workout-blast-forest-fruits",
        "Pre-workout formula with 200mg of caffeine, beta-alanine and L-citrulline for energy, focus and pump.",
        129.99,
        30,
        390,
        30,
    ),
    (
        "pre-workout",
        "NordStrength",
        "Pump Stimulant-Free",
        "pump-stimulant-free",
        "Caffeine-free pre-workout with citrulline malate and beetroot nitrates. Suitable for evening training.",
        109.99,
        0,
        350,
        25,
    ),
    (
        "amino-acids",
        "IronCore Nutrition",
        "BCAA 2:1:1 Lemon 400g",
        "bcaa-211-lemon-400g",
        "Branched-chain amino acids in a 2:1:1 ratio, with electrolytes. Refreshing lemon taste.",
        99.99,
        45,
        400,
        40,
    ),
    (
        "amino-acids",
        "PureForm Labs",
        "EAA Complex Mango",
        "eaa-complex-mango",
        "All 9 essential amino acids in a fast-absorbing formula, ideal during training.",
        114.99,
        22,
        300,
        30,
    ),
    (
        "vitamins-and-minerals",
        "NordStrength",
        "Magnesium Bisglycinate 120 Capsules",
        "magnesium-bisglycinate-120-capsules",
        "Chelated magnesium with high bioavailability, supports muscle function and reduces fatigue.",
        59.99,
        60,
        150,
        120,
    ),
    (
        "vitamins-and-minerals",
        "TitanFuel",
        "Omega-3 Fish Oil 90 Capsules",
        "omega-3-fish-oil-90-capsules",
        "Purified fish oil with EPA and DHA, supports heart and joint health.",
        69.99,
        38,
        140,
        90,
    ),
]


def seed_database():
    admin_role = Role(name=Role.ADMIN)
    customer_role = Role(name=Role.CUSTOMER)

    admin = User(full_name="GymShop Administrator", email="admin@gymshop.test", role=admin_role)
    admin.set_password("Admin123!")
    customer = User(full_name="John Smith", email="client@gymshop.test", role=customer_role)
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
        shipping_address="10 Example Street, Bucharest",
        phone="0712345678",
        created_at=datetime(2026, 10, 2, 14, 25),
    )
    delivered_order.items = [
        OrderItem(product=products["creatine-monohydrate-300g"], quantity=2, unit_price=89.99),
        OrderItem(product=products["whey-protein-chocolate-2kg"], quantity=1, unit_price=219.99),
    ]

    db.session.add_all([admin, customer, *categories.values(), *brands.values(), *products.values()])
    db.session.add(delivered_order)
    db.session.commit()
