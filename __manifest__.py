{
    "name": "POS Customer Debt Management",
    "summary": "Manage customer debt and pay-later transactions in Point of Sale",
    "description": """
POS Customer Debt Management

This module adds customer debt (pay-later / credit sales) functionality to Odoo Point of Sale.

Main features:
- Allow POS users to create sales with customer debt (pay later).
- Track customer outstanding balances directly from POS.
- Display customer debt information in the POS interface.
- Allow customers to settle their debt in future POS orders.
- Prevent sales when customer debt exceeds configured limits.
- Designed to be extendable with Accounting integration (account.move, receivable).

Typical use cases:
- Retail stores allowing trusted customers to buy now and pay later.
- Managing customer receivables directly from Point of Sale.
- Combining cash, card, and debt payments in a single POS order.

This module focuses on POS-centric debt management and can be extended
to synchronize customer debt with Odoo Accounting modules.
    """,
    "author": "Connecta",
    "website": "https://connecta.vn",
    "category": "Point of Sale",
    "version": "19.0.1.0.0",
    "license": "LGPL-3",
    "depends": [
        "point_of_sale",
        "pos_settle_due",
        "contacts",
        "mail"
    ],
    "data": [
        "security/ir.model.access.csv",
        "views/pos_config_view.xml",
        "views/pos_order_view.xml",
        "views/pos_settle_debt_menu.xml",
        "views/pos_settle_debt_order_invoice_view.xml",
        "views/pos_settle_debt_order_view.xml",
        "views/res_config_setting_view.xml",
        "views/settle_configuration_views.xml",
        "views/settle_action_history_views.xml",
        "wizard/pos_settle_debt_wiard.xml"
    ],
    "assets": {
        "point_of_sale._assets_pos": [
            "pos_customer_debt/static/src/**/*",
        ],
    },
    "installable": True,
    "application": False,
    "auto_install": False,
}
