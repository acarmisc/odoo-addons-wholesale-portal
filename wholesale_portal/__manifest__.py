{
    "name": "Reseller Wholesale Portal",
    "version": "1.0",
    "category": "Sales/Website",
    "summary": "Portal for resellers to create and manage wholesale orders",
    "description": """
        Reseller Wholesale Portal for Odoo 19
        ======================================
        
        Features:
        - Location selection for reseller orders
        - Quick sale order creation interface
        - Multi-SO submission from draft to sent
        - Order history and tracking
    """,
    "author": "Abstract CES",
    "website": "https://abstractces.com",
    "license": "LGPL-3",
    "depends": [
        "sale",
        "sale_management",
        "portal",
        "website",
    ],
    "data": [
        "security/ir.model.access.csv",
        "data/demo_locations.xml",
        "data/demo_users.xml",
        "views/portal_templates.xml",
        "views/sale_order_views.xml",
    ],
    "assets": {
        "web.assets_frontend": [
            "wholesale_portal/static/src/css/portal.css",
        ],
    },
    "installable": True,
    "application": False,
    "auto_install": False,
}
