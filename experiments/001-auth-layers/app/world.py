"""Demo tenants, people and notes. Every credential here is fake."""

PASSWORD = "demo-password-not-a-secret"

USERS = {
    "u-admin": "admin@acme.example",
    "u-viewer": "viewer@acme.example",
    "u-agency": "agency@orbit.example",
    "u-globex": "admin@globex.example",
    "u-guest": "guest@nowhere.example",
}

MEMBERSHIPS = {
    ("acme", "u-admin"): "admin",
    ("acme", "u-viewer"): "viewer",
    ("acme", "u-agency"): "viewer",
    ("globex", "u-agency"): "admin",
    ("globex", "u-globex"): "admin",
}

NOTES = {
    "a1": ("acme", "Acme launch plan"),
    "g1": ("globex", "Globex pricing"),
}
